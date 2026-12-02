package org.shadowrealm.messenger

import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.Assert.*
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.matrix.rustcomponents.sdk.*
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean

@RunWith(AndroidJUnit4::class)
class MatrixAcceptanceTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private fun onMain(block:()->Unit) = instrumentation.runOnMainSync(block)
    private fun waitUntil(label:String, condition:()->Boolean) {
        val until=System.currentTimeMillis()+90000
        while(System.currentTimeMillis()<until) {var ok=false;onMain {ok=condition()};if(ok)return;Thread.sleep(150)}
        fail("Timed out: $label")
    }
    @Test fun testHttpsClientBuilder() = runBlocking {
        val client = ClientBuilder().homeserverUrl("https://matrix.org").inMemoryStore().build()
        try { assertNotNull(client.getProfile("@matrix:matrix.org")) }
        catch(e:ClientException.MatrixApi) { assertTrue("Public server returned a Matrix API response",e.code.isNotBlank()) }
        finally {client.close()}
    }
    @Test fun testUntrustedFixtureIsRejected() = runBlocking {
        val f=File(instrumentation.targetContext.filesDir,"fixture.json")
        if(!f.isFile())return@runBlocking
        val data=JSONObject(f.readText())
        val client=ClientBuilder().homeserverUrl(data.getString("server")).inMemoryStore().build()
        try {
            try { kotlinx.coroutines.withTimeout(15000){client.getProfile("@qa_android:localhost")};fail("Untrusted fixture must not connect") }
            catch(e:ClientException){assertTrue("TLS rejection should name certificate verification",e.message.orEmpty().contains("certificate",true)||e.message.orEmpty().contains("UnknownIssuer",true))}
        } finally {client.close()}
    }
    @Test fun testEncryptedRoundTripAndSessionRestore() = runBlocking {
        org.junit.Assume.assumeTrue("E2E fixture uses the QA-only trust-anchor build",BuildConfig.QA_FIXTURE)
        println("Matrix Rust SDK source: " + sdkGitSha())
        val context=instrumentation.targetContext
        val fixture=File(context.filesDir,"fixture.json")
        if(!fixture.isFile()) return@runBlocking
        val data=JSONObject(fixture.readText())
        val cert=java.security.cert.CertificateFactory.getInstance("X.509").generateCertificate(File(context.filesDir,"test-ca.crt").inputStream())
        val keys=java.security.KeyStore.getInstance(java.security.KeyStore.getDefaultType()).apply{load(null);setCertificateEntry("fixture",cert)}
        val factory=javax.net.ssl.TrustManagerFactory.getInstance(javax.net.ssl.TrustManagerFactory.getDefaultAlgorithm()).apply{init(keys)}
        val ssl=javax.net.ssl.SSLContext.getInstance("TLS").apply{init(null,factory.trustManagers,null)}
        val probe=java.net.URL(data.getString("server")+"/_matrix/client/versions").openConnection() as javax.net.ssl.HttpsURLConnection
        probe.sslSocketFactory=ssl.socketFactory;probe.connectTimeout=10000;probe.readTimeout=10000
        assertEquals("Fixture TLS transport",200,probe.responseCode);probe.disconnect()
        val engine=MessengerEngine(context)
        onMain { engine.foreground=true;engine.login(data.getString("server"),data.getString("username"),data.getString("password")) }
        waitUntil("sign in") {!engine.busy}
        assertNotNull("Engine sign in failed: ${engine.status}",engine.client)
        val c=engine.client!!
        val peer=ClientBuilder().homeserverUrl(data.getString("server")).inMemoryStore()
            .addRootCertificates(listOf(cert.encoded)).disableBuiltInRootCertificates()
            .autoEnableBackups(false).autoEnableCrossSigning(false).build()
        peer.login(data.getString("bob_username"),data.getString("bob_password"),"Android fixture peer",null)
        val roomId=c.createRoom(CreateRoomParameters(name="Android encrypted acceptance",isEncrypted=true,isDirect=true,visibility=RoomVisibility.Private,preset=RoomPreset.PRIVATE_CHAT,invite=listOf(peer.session().userId)))
        peer.syncOnceV2(SyncSettingsV2(timeoutMs=1000u))
        val peerRoom=peer.getRoom(roomId) ?: error("Peer invite missing")
        peerRoom.join();peer.syncOnceV2(SyncSettingsV2(timeoutMs=1000u))
        c.syncOnceV2(SyncSettingsV2(timeoutMs=1000u))
        assertTrue(peerRoom.isEncrypted())
        onMain {engine.openRoom(roomId)}
        waitUntil("room open") {!engine.busy}
        val sent=AtomicBoolean(false)
        val body="Android encrypted roundtrip " + java.util.UUID.randomUUID()
        onMain {engine.send(body){sent.set(true)}}
        waitUntil("message queued") {!engine.busy&&sent.get()}
        val peerTimeline=peerRoom.timeline()
        val incoming=mutableListOf<TimelineItem>()
        val received=AtomicBoolean(false)
        val receivedFile=java.util.concurrent.atomic.AtomicReference<FileMessageContent?>()
        val receivedEventId=java.util.concurrent.atomic.AtomicReference<String?>()
        val listener=peerTimeline.addListener(object:TimelineListener {
            override fun onUpdate(diff:List<TimelineDiff>) {
                synchronized(incoming) {
                    for(d in diff)when(d){
                        is TimelineDiff.Append->incoming.addAll(d.values)
                        is TimelineDiff.Reset->{incoming.clear();incoming.addAll(d.values)}
                        is TimelineDiff.PushBack->incoming.add(d.value)
                        is TimelineDiff.PushFront->incoming.add(0,d.value)
                        is TimelineDiff.Set->incoming[d.index.toInt()]=d.value
                        is TimelineDiff.Insert->incoming.add(d.index.toInt(),d.value)
                        is TimelineDiff.Remove->incoming.removeAt(d.index.toInt())
                        TimelineDiff.Clear->incoming.clear()
                        TimelineDiff.PopFront->if(incoming.isNotEmpty())incoming.removeAt(0)else Unit
                        TimelineDiff.PopBack->if(incoming.isNotEmpty())incoming.removeAt(incoming.lastIndex)else Unit
                        is TimelineDiff.Truncate->while(incoming.size>d.length.toInt())incoming.removeAt(incoming.lastIndex)
                    }
                    for (i in incoming) {
                        val event=i.asEvent() ?: continue
                        val kind=(event.content as? TimelineItemContent.MsgLike)?.content?.kind as? MsgLikeKind.Message ?: continue
                        if(kind.content.body==body){received.set(true);receivedEventId.set((event.eventOrTransactionId as? EventOrTransactionId.EventId)?.eventId)}
                        val file=(kind.content.msgType as? MessageType.File)?.content
                        if(file?.filename=="acceptance-note.txt")receivedFile.set(file)
                    }
                }
            }
        })
        repeat(12) { if(!received.get()) {peer.syncOnceV2(SyncSettingsV2(timeoutMs=1000u));Thread.sleep(300)} }
        assertTrue("Peer decrypted sent text",received.get())
        peerTimeline.send(peerTimeline.createMessageContent(MessageType.Text(TextMessageContent("Peer reply "+body,null)))!!)
        waitUntil("reply decrypted in Android engine") {engine.messages.any{it.body=="Peer reply "+body}}
        val rawUrl=data.getString("server")+"/_matrix/client/v3/rooms/"+java.net.URLEncoder.encode(roomId,"UTF-8")+"/event/"+java.net.URLEncoder.encode(receivedEventId.get(),"UTF-8")
        val raw=java.net.URL(rawUrl).openConnection() as javax.net.ssl.HttpsURLConnection
        raw.sslSocketFactory=ssl.socketFactory;raw.setRequestProperty("Authorization","Bearer "+peer.session().accessToken)
        val wire=raw.inputStream.bufferedReader().use{it.readText()};raw.disconnect()
        assertEquals("m.room.encrypted",JSONObject(wire).getString("type"));assertFalse("No plaintext on wire",wire.contains(body))
        val original="Private file test - Android encrypted attachment".toByteArray()
        val upload=File(context.cacheDir,"acceptance-upload.txt").apply{writeBytes(original)}
        onMain {engine.sendFile(android.net.Uri.fromFile(upload),"acceptance-note.txt","text/plain")}
        waitUntil("file uploaded") {!engine.busy}
        assertEquals("File sent",engine.status)
        repeat(12){if(receivedFile.get()==null){peer.syncOnceV2(SyncSettingsV2(timeoutMs=1000u));Thread.sleep(250)}}
        val file=receivedFile.get() ?: error("Encrypted attachment not received")
        val downloaded=peer.getMediaFile(file.source,file.filename,"text/plain",false,null)
        assertArrayEquals(original,File(downloaded.path()).readBytes());downloaded.close()
        val saved=File(context.cacheDir,"acceptance-saved.txt")
        onMain{engine.saveFile(AttachmentRow(file.source,file.filename,"text/plain",file.info?.size),android.net.Uri.fromFile(saved))}
        waitUntil("file saved") {!engine.busy};assertArrayEquals(original,saved.readBytes());upload.delete();saved.delete()
        val oldDevice=c.deviceId()
        onMain {engine.stopSync();engine.closeRoom()}
        c.close()
        val restored=MessengerEngine(context)
        onMain {restored.foreground=true;restored.restore()}
        waitUntil("saved session restore") {!restored.busy}
        assertNotNull(restored.client)
        assertEquals(oldDevice,restored.client!!.deviceId())
        onMain {restored.openRoom(roomId)}
        waitUntil("decrypted saved history restored") {!restored.busy&&restored.messages.any{it.body==body}}
        onMain {restored.logout()}
        waitUntil("sign out") {!restored.busy}
        assertNull(restored.client)
        listener.cancel();listener.close();peerTimeline.close();peer.logout();peer.close()
    }
}
