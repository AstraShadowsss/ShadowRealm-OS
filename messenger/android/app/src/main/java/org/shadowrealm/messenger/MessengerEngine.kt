package org.shadowrealm.messenger

import android.content.Context
import kotlinx.coroutines.*
import org.json.JSONObject
import org.matrix.rustcomponents.sdk.*
import uniffi.matrix_sdk_base.EncryptionState
import java.io.File
import java.util.UUID

object Rules {
    fun homeserver(value: String): String {
        val uri = java.net.URI(value.trim())
        require(uri.scheme == "https" && !uri.host.isNullOrEmpty() && uri.userInfo == null && uri.rawQuery == null && uri.rawFragment == null) { "Use an HTTPS homeserver address without credentials or a query." }
        return value.trim().trimEnd('/')
    }
    fun message(value: String): String {
        require(value.isNotBlank()) { "Write a message first." }
        require(value.toByteArray().size <= 32000) { "This message is too long." }
        return value
    }
}

data class RoomRow(val id: String, val name: String, val encrypted: Boolean, val invited: Boolean, val unread: ULong)
data class AttachmentRow(val source: MediaSource, val name: String, val mime: String, val size: ULong?)
data class MessageRow(val id: String, val sender: String, val body: String, val own: Boolean, val timestamp: Long, val state: String, val attachment: AttachmentRow? = null, val failedSend: EventOrTransactionId? = null)

class MessengerEngine(private val context: Context) {
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val vault = SecureVault(context)
    private var profile: JSONObject? = null
    var client: Client? = null; private set
    var currentRoom: Room? = null; private set
    private var timeline: Timeline? = null
    private var timelineTask: TaskHandle? = null
    private var syncTask: TaskHandle? = null
    private val items = mutableListOf<TimelineItem>()
    var rooms = listOf<RoomRow>(); private set
    var messages = listOf<MessageRow>(); private set
    var status = "Sign in with a Matrix account."; private set
    var busy = false; private set
    var onChange: (() -> Unit)? = null
    var foreground = false
    private var roomGeneration = 0
    private val delegate = object: ClientSessionDelegate {
        override fun retrieveSessionFromKeychain(userId: String): Session {
            val data = vault.load() ?: error("No saved session")
            check(data.getString("userId") == userId)
            return decodeSession(data)
        }
        override fun saveSessionInKeychain(session: Session) {
            synchronized(this@MessengerEngine) {
                val data = profile ?: return
                encodeSession(data, session)
                vault.save(data)
            }
        }
    }
    private fun changed() { onChange?.invoke() }
    fun run(label: String, action: suspend () -> Unit) {
        if (busy) return
        scope.launch {
            busy = true; status = label; changed()
            try { action() }
            catch (e: CancellationException) { throw e }
            catch (e: ClientBuildException) { status = "Could not connect to the homeserver: ${e.message}" }
            catch (e: IllegalArgumentException) { status = e.message ?: "Check the information and try again." }
            catch (e: Exception) { status = "Could not complete this action (${e.javaClass.simpleName}). Check your connection and account details, then try again." }
            finally { busy = false; changed() }
        }
    }
    private suspend fun makeClient(server: String, data: JSONObject): Client {
        val folder = File(context.noBackupFilesDir, "matrix/" + data.getString("profile")).apply { mkdirs() }
        val cache = File(context.cacheDir, "matrix/" + data.getString("profile")).apply { mkdirs() }
        var builder = ClientBuilder().homeserverUrl(Rules.homeserver(server))
        if (BuildConfig.QA_FIXTURE && java.net.URI(server).host in setOf("localhost", "127.0.0.1", "10.0.2.2")) {
            val resource=context.resources.getIdentifier("qa_fixture_ca","raw",context.packageName)
            check(resource!=0) { "QA trust anchor missing" }
            val der=context.resources.openRawResource(resource).use { java.security.cert.CertificateFactory.getInstance("X.509").generateCertificate(it).encoded }
            builder=builder.addRootCertificates(listOf(der)).disableBuiltInRootCertificates()
        }
        return builder
            .sqliteStore(SqliteStoreBuilder(folder.absolutePath, cache.absolutePath).passphrase(data.getString("storeSecret")))
            .setSessionDelegate(delegate).userAgent("ShadowMessenger-Android/0.1.0")
            .autoEnableCrossSigning(false).autoEnableBackups(false).build()
    }
    fun login(server: String, user: String, password: String) = run("Signing in…") {
        check(client == null)
        val data = JSONObject().put("profile", UUID.randomUUID().toString()).put("storeSecret", vault.randomSecret())
        val candidate = try {makeClient(Rules.homeserver(server), data)} catch(e:Exception){removeProfile(data.getString("profile"));throw e}
        try {
            candidate.login(user.trim(), password, "Shadow Messenger Android", null)
            encodeSession(data, candidate.session()); vault.save(data)
            profile = data; client = candidate; status = "Connected. Loading conversations…"; startSync()
        } catch (e: Exception) {
            try { candidate.logout() } catch (_: Exception) {}
            candidate.close(); removeProfile(data.getString("profile")); throw e
        }
    }
    fun restore() = run("Restoring saved account…") {
        val data = vault.load()
        if (data == null) { status = "No saved account on this device."; return@run }
        val candidate = makeClient(data.getString("homeserver"), data)
        try {
            profile = data
            candidate.restoreSession(decodeSession(data)); client = candidate
            status = "Account restored. Connecting…"; startSync()
        } catch (e: Exception) { candidate.close(); profile = null; throw e }
    }
    fun startSync() {
        val c = client ?: return
        if (!foreground || syncTask != null) return
        syncTask = c.syncV2(SyncSettingsV2(timeoutMs = 30000u), object: SyncListenerV2 {
            override fun onUpdate(response: SyncResponseV2) {
                scope.launch { refreshRooms(); status = "Connected"; changed() }
            }
        })
        scope.launch { refreshRooms(); changed() }
    }
    fun stopSync() { syncTask?.cancel(); syncTask?.close(); syncTask = null }
    suspend fun refreshRooms() {
        val c = client ?: return
        rooms = c.rooms().filter { !it.isSpace() }.mapNotNull { r ->
            val info = r.roomInfo()
            if (info.membership != Membership.JOINED && info.membership != Membership.INVITED) null
            else RoomRow(r.id(), r.displayName() ?: r.id(), info.encryptionState == EncryptionState.ENCRYPTED, info.membership == Membership.INVITED, info.numUnreadNotifications)
        }.sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER) { it.name })
    }
    fun openRoom(id: String) = run("Opening conversation…") {
        roomGeneration++
        val generation = roomGeneration
        timelineTask?.cancel(); timelineTask?.close(); timelineTask = null
        timeline?.close(); timeline = null; items.clear(); messages = emptyList()
        val room = client?.getRoom(id) ?: error("Room unavailable")
        currentRoom = room
        if (rooms.firstOrNull { it.id == id }?.invited == true) { status = "Invitation - choose Accept to join."; return@run }
        val t = room.timeline(); timeline = t
        timelineTask = t.addListener(object: TimelineListener {
            override fun onUpdate(diff: List<TimelineDiff>) {
                scope.launch {
                    if (generation != roomGeneration) return@launch
                    applyDiff(diff); changed()
                }
            }
        })
        status = if (room.isEncrypted()) "End-to-end encrypted conversation" else "This conversation is not encrypted"
    }
    private fun applyDiff(diff: List<TimelineDiff>) {
        for (d in diff) when (d) {
            is TimelineDiff.Append -> items.addAll(d.values)
            TimelineDiff.Clear -> items.clear()
            is TimelineDiff.PushFront -> items.add(0,d.value)
            is TimelineDiff.PushBack -> items.add(d.value)
            TimelineDiff.PopFront -> if (items.isNotEmpty()) items.removeAt(0) else Unit
            TimelineDiff.PopBack -> if (items.isNotEmpty()) items.removeAt(items.lastIndex) else Unit
            is TimelineDiff.Insert -> items.add(d.index.toInt(), d.value)
            is TimelineDiff.Set -> items[d.index.toInt()] = d.value
            is TimelineDiff.Remove -> items.removeAt(d.index.toInt())
            is TimelineDiff.Truncate -> while (items.size > d.length.toInt()) items.removeAt(items.lastIndex)
            is TimelineDiff.Reset -> { items.clear(); items.addAll(d.values) }
        }
        messages = items.mapNotNull { item ->
            val e = item.asEvent() ?: return@mapNotNull null
            val content = (e.content as? TimelineItemContent.MsgLike)?.content?.kind
            val body = when(content) {
                is MsgLikeKind.Message -> content.content.body
                is MsgLikeKind.UnableToDecrypt -> "Unable to decrypt. Recover your keys in Settings."
                MsgLikeKind.Redacted -> "Message removed"
                is MsgLikeKind.Sticker -> "Sticker: " + content.body
                else -> return@mapNotNull null
            }
            val id = when(val eventId = e.eventOrTransactionId) {
                is EventOrTransactionId.EventId -> eventId.eventId
                is EventOrTransactionId.TransactionId -> eventId.transactionId
            }
            val file = ((content as? MsgLikeKind.Message)?.content?.msgType as? MessageType.File)?.content
            val attachment = file?.let { AttachmentRow(it.source, it.filename, it.info?.mimetype ?: "application/octet-stream", it.info?.size) }
            val state=when(e.localSendState){is EventSendState.NotSentYet->"Sending / queued";is EventSendState.SendingFailed->"Sending failed";is EventSendState.Sent->"Sent";null->""}
            MessageRow(id, e.sender, body, e.isOwn, e.timestamp.toLong(), state, attachment, if(e.localSendState is EventSendState.SendingFailed)e.eventOrTransactionId else null)
        }
    }
    fun send(body: String, done: () -> Unit) = run("Sending…") {
        val text = Rules.message(body)
        val t = timeline ?: error("Open a conversation first")
        t.send(t.createMessageContent(MessageType.Text(TextMessageContent(text, null))) ?: error("Message unavailable"))
        done(); status = "Message queued"
    }
    fun retryMessage(id:EventOrTransactionId) = run("Retrying message…") {
        currentRoom?.enableSendQueue(true);timeline?.retrySend(id,SendTarget.Event);status="Retry requested"
    }
    fun discardMessage(id:EventOrTransactionId) = run("Removing queued message…") {
        timeline?.abortSend(id,SendTarget.Event);status="Queued message removed"
    }
    fun sendFile(uri: android.net.Uri, name: String, mime: String) = run("Sending file…") {
        val t=timeline ?: error("Open a conversation first")
        val folder=File(context.cacheDir,"uploads/"+UUID.randomUUID()).apply{mkdirs()}
        val file=File(folder, safeFilename(name))
        try {
            withContext(Dispatchers.IO) {
                context.contentResolver.openInputStream(uri).use { input ->
                    requireNotNull(input) { "Could not open the chosen file." }
                    file.outputStream().use { output ->
                        val buffer=ByteArray(65536);var total=0L
                        while(true){val count=input.read(buffer);if(count<0)break;total+=count;require(total<=MAX_FILE_BYTES){"Files must be 25 MiB or smaller."};output.write(buffer,0,count)}
                    }
                }
            }
            val handle=t.sendFile(UploadParameters(UploadSource.File(file.absolutePath),null,null,null,null),FileInfo(mime,file.length().toULong(),null,null))
            try {handle.join()} finally {handle.close()}
            status="File sent"
        } finally {withContext(Dispatchers.IO){folder.deleteRecursively()}}
    }
    fun saveFile(attachment: AttachmentRow, destination: android.net.Uri) = run("Saving file…") {
        require(attachment.size==null || attachment.size<=MAX_FILE_BYTES.toULong()){ "This file exceeds the preview's 25 MiB download limit." }
        val c=client ?: error("Sign in first")
        val media=c.getMediaFile(attachment.source,safeFilename(attachment.name),attachment.mime,false,null)
        try {
            withContext(Dispatchers.IO) {
                val file=File(media.path());require(file.length()<=MAX_FILE_BYTES){"This file exceeds 25 MiB."}
                context.contentResolver.openOutputStream(destination,"wt").use { output -> requireNotNull(output){"Could not save to the chosen location."};file.inputStream().use{it.copyTo(output)} }
            }
            status="File saved"
        } finally {media.close()}
    }
    fun loadEarlier() = run("Loading earlier messages…") { timeline?.paginateBackwards(30u); status = "Conversation updated" }
    fun joinInvitation(id: String) = run("Joining conversation…") {
        client?.getRoom(id)?.join(); refreshRooms(); status = "Invitation accepted. Open the conversation."; currentRoom = null
    }
    fun newConversation(userId: String) = run("Creating encrypted conversation…") {
        require(userId.startsWith("@") && userId.contains(":")) { "Enter a full Matrix ID, such as @name:example.org." }
        val c = client ?: error("Sign in first")
        val existing = c.getDmRoom(userId)
        if (existing == null) c.createRoom(CreateRoomParameters(name = null, isEncrypted = true, isDirect = true,
            visibility = RoomVisibility.Private, preset = RoomPreset.PRIVATE_CHAT, invite = listOf(userId)))
        refreshRooms(); status = "Conversation ready. Refresh if it has not appeared yet."
    }
    fun recover(key: String) = run("Recovering encryption keys…") {
        require(key.isNotBlank()) { "Enter your recovery key." }
        client?.encryption()?.recover(key); status = "Encryption keys recovered. Reopen the conversation."
    }
    fun logout() = run("Signing out…") {
        val c = client ?: return@run
        c.logout()
        stopSync(); timelineTask?.cancel(); timelineTask?.close(); timelineTask = null
        timeline?.close(); timeline = null; currentRoom = null; client = null; c.close()
        val oldProfile = profile?.optString("profile"); profile = null; vault.clear()
        if (!oldProfile.isNullOrEmpty()) removeProfile(oldProfile)
        rooms = emptyList(); items.clear(); messages = emptyList(); status = "Signed out on this device."
    }
    private fun removeProfile(id:String) {
        check(UUID.fromString(id).toString()==id)
        File(context.noBackupFilesDir,"matrix/$id").deleteRecursively()
        File(context.cacheDir,"matrix/$id").deleteRecursively()
    }
    fun closeRoom() { currentRoom = null; roomGeneration++; timelineTask?.cancel(); timelineTask?.close(); timelineTask = null; timeline?.close(); timeline = null; items.clear(); messages=emptyList(); changed() }
    fun securitySummary(): String = client?.let { "Account: ${it.session().userId}\nDevice: ${it.deviceId()}\nVerification: ${it.encryption().verificationState()}\nRecovery: ${it.encryption().recoveryState()}" } ?: "Not signed in"
    companion object {
        const val MAX_FILE_BYTES=25L*1024*1024
        fun safeFilename(value:String):String {
            val clean=value.substringAfterLast('/').substringAfterLast('\\').map { if(it.isISOControl()||it==':') '_' else it }.joinToString("").take(120).trim()
            return clean.takeUnless{it.isBlank()||it=="."||it==".."} ?: "attachment"
        }
    }
    private fun encodeSession(data: JSONObject, s: Session) {
        data.put("accessToken",s.accessToken).put("refreshToken",s.refreshToken ?: JSONObject.NULL)
            .put("userId",s.userId).put("deviceId",s.deviceId).put("homeserver",s.homeserverUrl)
            .put("oauthData",s.oauthData ?: JSONObject.NULL).put("slidingSync",s.slidingSyncVersion.name)
    }
    private fun decodeSession(data: JSONObject) = Session(data.getString("accessToken"), data.optString("refreshToken").takeUnless { it.isBlank() || it == "null" },
        data.getString("userId"),data.getString("deviceId"),data.getString("homeserver"),
        data.optString("oauthData").takeUnless { it.isBlank() || it == "null" },SlidingSyncVersion.valueOf(data.getString("slidingSync")))
}
