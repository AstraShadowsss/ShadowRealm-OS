package org.shadowrealm.messenger

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.*
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.*
import android.widget.*
import org.json.JSONObject
import java.text.DateFormat
import java.util.Date

class MainActivity: Activity() {
    companion object { private var sharedEngine: MessengerEngine? = null }
    private lateinit var engine: MessengerEngine
    private lateinit var root: LinearLayout
    private val settings by lazy { getSharedPreferences("appearance", MODE_PRIVATE) }
    private var paletteId = "neon"
    private var scale = 100
    private var bg = Color.BLACK; private var fg = Color.WHITE; private var accent = Color.CYAN
    private var light = false
    private var page = "conversations"
    private var search = ""
    private var serverDraft = "https://matrix.org"; private var userDraft = ""
    private var passwordDraft = ""
    private val drafts = mutableMapOf<String,String>()
    private var renderPending = false
    private var statusView: TextView? = null
    private var pendingSave: AttachmentRow? = null
    private var pendingAttachmentRoomId: String? = null
    private var scrollView: ScrollView? = null
    private var renderedRoom: String? = null
    private var snapshot: List<Any?> = emptyList()
    private fun engineSnapshot():List<Any?> = listOf(engine.client!=null,engine.currentRoom?.id(),engine.rooms,engine.messages,engine.busy)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        engine = sharedEngine ?: MessengerEngine(applicationContext).also { sharedEngine = it }
        paletteId=settings.getString("theme","neon") ?: "neon"; scale=settings.getInt("textScale",100).coerceIn(75,200)
        engine.onChange = { if(page=="settings" || snapshot==engineSnapshot()) statusView?.text=engine.status else queueRender() }
        render()
    }
    override fun onStart() { super.onStart(); engine.foreground=true;engine.startSync() }
    override fun onStop() { engine.foreground=false;engine.stopSync(); super.onStop() }
    override fun onDestroy() { engine.onChange=null; passwordDraft="";super.onDestroy() }
    override fun onConfigurationChanged(config: android.content.res.Configuration) { super.onConfigurationChanged(config);render() }
    @Deprecated("Deprecated in Java") override fun onBackPressed() {
        if (engine.currentRoom != null) { engine.closeRoom();return }
        if (page != "conversations") {page="conversations";render();return}
        super.onBackPressed()
    }
    private fun dp(n: Int)= (n*resources.displayMetrics.density).toInt()
    private fun text(value: String, size: Float=16f, bold:Boolean=false): TextView = TextView(this).apply {
        text=value;setTextColor(fg);textSize=size*scale/100f
        if(bold) setTypeface(typeface,Typeface.BOLD)
        setPadding(dp(2),dp(6),dp(2),dp(6))
    }
    private fun shape(fill:Int,stroke:Int=accent,radius:Float=14f)=GradientDrawable().apply{
        setColor(fill);cornerRadius=dp(radius.toInt()).toFloat();setStroke(dp(1),stroke)
    }
    private fun mixed(c:Int, amount:Float):Int = Color.rgb(
        (Color.red(bg)*(1-amount)+Color.red(c)*amount).toInt(),
        (Color.green(bg)*(1-amount)+Color.green(c)*amount).toInt(),
        (Color.blue(bg)*(1-amount)+Color.blue(c)*amount).toInt())
    private fun column()=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL }
    private fun row()=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
    private fun LinearLayout.add(view:View, weight:Float=0f) {
        val lp=LinearLayout.LayoutParams(if(weight>0)0 else ViewGroup.LayoutParams.MATCH_PARENT,ViewGroup.LayoutParams.WRAP_CONTENT,weight)
        lp.setMargins(dp(3),dp(4),dp(3),dp(4));addView(view,lp)
    }
    private fun button(label:String,primary:Boolean=false,action:()->Unit):Button=Button(this).apply {
        text=label;textSize=14f*scale/100f;isAllCaps=false;minHeight=dp(48);minimumHeight=dp(48)
        val components=listOf(Color.red(accent),Color.green(accent),Color.blue(accent)).map{val c=it/255.0;if(c<=0.04045)c/12.92 else Math.pow((c+0.055)/1.055,2.4)}
        val luminance=components[0]*.2126+components[1]*.7152+components[2]*.0722
        val ink=if(luminance>.179)Color.rgb(8,12,18)else Color.WHITE
        setTextColor(if(primary)ink else fg);background=shape(if(primary)accent else mixed(fg,.06f))
        contentDescription=label;setPadding(dp(12),dp(8),dp(12),dp(8));setOnClickListener{action()}
    }
    private fun entry(hint:String,value:String="",secret:Boolean=false,onEdit:(String)->Unit={}):EditText=EditText(this).apply{
        this.hint=hint;setText(value);setTextColor(fg);setHintTextColor(mixed(fg,.6f));textSize=16f*scale/100f
        background=shape(mixed(fg,.035f),mixed(fg,.25f));setPadding(dp(12),dp(8),dp(12),dp(8));minHeight=dp(50)
        inputType=if(secret)InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD else InputType.TYPE_CLASS_TEXT
        isSingleLine=true;contentDescription=hint
        when(hint){"Password"->{setAutofillHints(View.AUTOFILL_HINT_PASSWORD);isSaveEnabled=false};"Matrix account"->setAutofillHints(View.AUTOFILL_HINT_USERNAME);else->importantForAutofill=View.IMPORTANT_FOR_AUTOFILL_NO}
        addTextChangedListener(object:TextWatcher{override fun beforeTextChanged(s:CharSequence?,start:Int,count:Int,after:Int){};override fun onTextChanged(s:CharSequence?,start:Int,before:Int,count:Int){onEdit(s.toString())};override fun afterTextChanged(s:Editable?){} })
    }
    private fun queueRender(){if(renderPending)return;renderPending=true;window.decorView.post{renderPending=false;if(!isFinishing)render()}}
    private fun render(){
        val previous=scrollView
        val oldY=previous?.scrollY ?: 0
        val oldHeight=previous?.getChildAt(0)?.height ?: 0
        val follow=previous==null || renderedRoom!=engine.currentRoom?.id() || oldHeight-(previous.height+oldY)<dp(96)
        renderedRoom=engine.currentRoom?.id();snapshot=engineSnapshot()
        val palettes=JSONObject(assets.open("appearance-modes.json").bufferedReader().use{it.readText()})
        val selected=palettes.optJSONObject(paletteId) ?: palettes.getJSONObject("neon")
        bg=Color.parseColor(selected.getString("background"));fg=Color.parseColor(selected.getString("foreground"));accent=Color.parseColor(selected.getString("accent"));light=selected.optBoolean("light")
        window.statusBarColor=bg;window.navigationBarColor=bg
        window.decorView.systemUiVisibility=if(light)View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR else 0
        root=column().apply{setBackgroundColor(bg);setPadding(dp(12),dp(8),dp(12),dp(8))}
        root.setOnApplyWindowInsetsListener { view, insets ->
            if(Build.VERSION.SDK_INT>=30){ val bars=insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout());view.setPadding(dp(12)+bars.left,dp(8)+bars.top,dp(12)+bars.right,dp(8)+bars.bottom) }
            else { view.setPadding(dp(12)+insets.systemWindowInsetLeft,dp(8)+insets.systemWindowInsetTop,dp(12)+insets.systemWindowInsetRight,dp(8)+insets.systemWindowInsetBottom) }
            insets
        }
        setContentView(root);root.requestApplyInsets()
        val header=row()
        val icon=ImageView(this).apply{setImageResource(resources.getIdentifier("messenger_"+paletteId.replace('-','_'),"drawable",packageName).takeIf{it!=0} ?: R.drawable.messenger_icon);contentDescription="Shadow Messenger"}
        header.addView(icon,LinearLayout.LayoutParams(dp(42),dp(42)))
        header.addView(text("Shadow Messenger",20f,true).apply{maxLines=1;ellipsize=android.text.TextUtils.TruncateAt.END},LinearLayout.LayoutParams(0,ViewGroup.LayoutParams.WRAP_CONTENT,1f))
        header.addView(button(if(page=="settings")"Back" else "Settings"){page=if(page=="settings")"conversations" else "settings";render()},LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(48)))
        root.add(header)
        statusView=text(engine.status,13f).apply{setTextColor(mixed(fg,.78f));accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE}
        root.add(statusView!!)
        val scroll=ScrollView(this).apply{isFillViewport=true;clipToPadding=false};scrollView=scroll
        val body=column();scroll.addView(body);root.addView(scroll,LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,0,1f))
        when {
            page=="settings" -> renderSettings(body,palettes)
            engine.client==null -> renderLogin(body)
            engine.currentRoom!=null -> renderChat(body)
            else -> renderRooms(body)
        }
        if(page!="settings" && engine.currentRoom!=null) scroll.post {if(follow)scroll.fullScroll(View.FOCUS_DOWN)else scroll.scrollTo(0,oldY)}
    }
    private fun renderLogin(body:LinearLayout){
        body.add(text("Your conversations. Your choice.",23f,true))
        body.add(text("Connect to a Matrix homeserver. Your password is used to sign in and is not saved. Encrypted rooms use the Matrix Rust SDK.",15f))
        body.add(entry("HTTPS homeserver",serverDraft){serverDraft=it}.apply{inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI})
        body.add(entry("Matrix account",userDraft){userDraft=it})
        body.add(entry("Password",passwordDraft,true){passwordDraft=it})
        body.add(button(if(engine.busy)"Signing in…" else "Sign in",true){
            val pw=passwordDraft;passwordDraft="";engine.login(serverDraft,userDraft,pw)
        }.apply{isEnabled=!engine.busy})
        body.add(button("Restore saved account"){engine.restore()}.apply{isEnabled=!engine.busy})
        body.add(text("This preview supports password-based Matrix accounts. Create an account with your preferred provider. SSO and calls are not included yet.",14f))
    }
    private fun renderRooms(body:LinearLayout){
        body.add(text("Conversations",23f,true))
        val actions=row();actions.add(button("New conversation"){newConversationDialog()},1f);actions.add(button("Refresh"){engine.run("Refreshing…"){engine.refreshRooms()}},1f);body.add(actions)
        val filter=entry("Find a conversation",search){search=it; filterRoomViews(body)}
        body.add(filter)
        fillRoomViews(body)
    }
    private var roomList:LinearLayout?=null
    private fun filterRoomViews(body:LinearLayout){roomList?.let{body.removeView(it)};fillRoomViews(body)}
    private fun fillRoomViews(body:LinearLayout){
        val list=column();roomList=list;body.add(list)
        val rows=engine.rooms.filter{it.name.contains(search,true)}
        if(rows.isEmpty())list.add(text("No conversations yet. Start an encrypted conversation or refresh after accepting an invitation.",15f))
        for(r in rows){
            val card=column().apply{background=shape(mixed(fg,.04f),mixed(accent,.35f));setPadding(dp(12),dp(6),dp(12),dp(6));isClickable=true;isFocusable=true;contentDescription="Open ${r.name}";setOnClickListener{engine.openRoom(r.id)}}
            card.add(text(r.name,18f,true));card.add(text(if(r.invited)"Invitation" else if(r.encrypted)"End-to-end encrypted" else "Not encrypted",13f))
            if(r.unread>0u)card.add(text("${r.unread} unread",13f))
            list.add(card)
        }
    }
    private fun renderChat(body:LinearLayout){
        val room=engine.currentRoom ?: return
        body.add(button("‹ Conversations"){engine.closeRoom()})
        body.add(text(room.displayName() ?: room.id(),22f,true))
        val info=engine.rooms.firstOrNull{it.id==room.id()}
        body.add(text(if(info?.encrypted==true)"End-to-end encrypted • device status in Settings" else "This conversation is not encrypted",13f))
        if(info?.invited==true){body.add(button("Accept invitation",true){engine.joinInvitation(room.id())});return}
        body.add(button("Load earlier messages"){engine.loadEarlier()}.apply{isEnabled=!engine.busy})
        if(engine.messages.isEmpty())body.add(text("No messages loaded yet.",15f))
        for(message in engine.messages){
            val bubble=column().apply{background=shape(if(message.own)mixed(accent,.16f)else mixed(fg,.06f),mixed(accent,.35f));setPadding(dp(12),dp(6),dp(12),dp(6))}
            bubble.add(text(message.sender,12f,true));bubble.add(text(message.body,16f).apply{setTextIsSelectable(true)})
            val whenText=DateFormat.getTimeInstance(DateFormat.SHORT).format(Date(message.timestamp))
            message.attachment?.let{attachment->bubble.add(button("Save file: "+attachment.name){pendingSave=attachment;startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(attachment.mime).putExtra(Intent.EXTRA_TITLE,MessengerEngine.safeFilename(attachment.name)),42)})}
            bubble.add(text(whenText+(if(message.state.isBlank())"" else " · "+message.state),11f))
            message.failedSend?.let { id ->
                val actions=row();actions.add(button("Retry"){engine.retryMessage(id)},1f);actions.add(button("Discard"){engine.discardMessage(id)},1f);bubble.add(actions)
            }
            body.add(bubble)
        }
        val draft=entry("Write a message",drafts[room.id()] ?: ""){drafts[room.id()]=it}.apply{isSingleLine=false;minLines=1;maxLines=4;inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES}
        val composer=column().apply{background=shape(mixed(fg,.025f),mixed(accent,.4f));setPadding(dp(5),dp(4),dp(5),dp(4))}
        composer.add(draft)
        val actions=row()
        actions.add(button("Attach file"){pendingAttachmentRoomId=room.id();startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),41)}.apply{isEnabled=!engine.busy},1f)
        actions.add(button("Send",true){engine.send(draft.text.toString()){drafts.remove(room.id())}}.apply{isEnabled=!engine.busy},1f)
        composer.add(actions);root.add(composer)
    }
    private fun renderSettings(body:LinearLayout,palettes:JSONObject){
        body.add(text("Appearance",23f,true))
        val ids=palettes.keys().asSequence().toList().sortedBy{palettes.getJSONObject(it).getString("label")}
        val labels=ids.map{palettes.getJSONObject(it).getString("label")}
        val spinner=Spinner(this).apply{adapter=object:ArrayAdapter<String>(this@MainActivity,android.R.layout.simple_spinner_dropdown_item,labels){
            override fun getView(position:Int,convertView:View?,parent:ViewGroup):View = super.getView(position,convertView,parent).also{(it as TextView).setTextColor(fg);it.textSize=16f*scale/100f}
        };setSelection(ids.indexOf(paletteId).coerceAtLeast(0));contentDescription="Messenger theme"}
        spinner.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{override fun onNothingSelected(parent:AdapterView<*>?){};override fun onItemSelected(parent:AdapterView<*>?,view:View?,position:Int,id:Long){if(paletteId!=ids[position]){paletteId=ids[position];settings.edit().putString("theme",paletteId).apply();render()}}}
        body.add(spinner)
        body.add(text("Text size: $scale%",16f,true))
        val sizing=row();sizing.add(button("Smaller"){setScale(scale-10)},1f);sizing.add(button("Reset"){setScale(100)},1f);sizing.add(button("Larger"){setScale(scale+10)},1f);body.add(sizing)
        body.add(text("Text also follows Android’s system font size. Messenger’s setting is saved on this device.",14f))
        body.add(text("Notifications & sound",21f,true))
        for((label, sound) in listOf("Message sound" to R.raw.message,"Mention sound" to R.raw.mention,"Sign-in sound" to R.raw.sign_on,"Sign-out sound" to R.raw.sign_off))body.add(button(label){playSound(sound)})
        body.add(button("Send test notification"){testNotification()})
        body.add(text("This development preview syncs while the app is in the foreground. Background push delivery is not implemented yet.",14f))
        body.add(text("Account & encryption",21f,true));body.add(text(engine.securitySummary(),14f).apply{setTextIsSelectable(true)})
        if(engine.client!=null){
            body.add(button("Recover encryption keys"){recoveryDialog()})
            body.add(button("Sign out of this device"){AlertDialog.Builder(this).setTitle("Sign out?").setMessage("This revokes this device’s session and removes its local encrypted account store. Keep your recovery key before signing out.").setNegativeButton("Cancel",null).setPositiveButton("Sign out"){_,_->engine.logout()}.show()})
        }
        body.add(text("About",21f,true));body.add(text("Shadow Messenger 0.1.0 preview\nNative Android interface · Matrix Rust SDK 26.11.17\nAndroid Keystore protects saved session credentials and the store passphrase. No analytics or advertising SDK is included.",14f))
        body.add(button("Licenses"){val t=assets.open("THIRD_PARTY_NOTICES.txt").bufferedReader().use{it.readText()};AlertDialog.Builder(this).setTitle("Licenses").setMessage(t).setPositiveButton("Close",null).show()})
    }
    @Deprecated("Deprecated in Java") override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?) {
        super.onActivityResult(requestCode,resultCode,data)
        if(resultCode!=RESULT_OK){if(requestCode==41)pendingAttachmentRoomId=null;if(requestCode==42)pendingSave=null;return}
        val uri=data?.data ?: return
        if(uri.scheme!="content"){statusView?.text="Choose a file through the document picker.";return}
        if(requestCode==41){
            val target=pendingAttachmentRoomId;pendingAttachmentRoomId=null
            if(target==null || engine.currentRoom?.id()!=target){statusView?.text="The conversation changed. Choose the file again in the intended conversation.";return}
            var name="attachment"
            contentResolver.query(uri,arrayOf(android.provider.OpenableColumns.DISPLAY_NAME),null,null,null)?.use{if(it.moveToFirst())name=it.getString(0) ?: name}
            engine.sendFile(uri,name,contentResolver.getType(uri) ?: "application/octet-stream")
        } else if(requestCode==42){pendingSave?.let{engine.saveFile(it,uri)};pendingSave=null}
    }
    private fun setScale(value:Int){scale=value.coerceIn(75,200);settings.edit().putInt("textScale",scale).apply();render()}
    private fun newConversationDialog(){
        val input=entry("@name:example.org")
        AlertDialog.Builder(this).setTitle("New encrypted conversation").setView(input).setNegativeButton("Cancel",null).setPositiveButton("Create"){_,_->engine.newConversation(input.text.toString())}.show()
    }
    private fun recoveryDialog(){
        val input=entry("Matrix recovery key",secret=true)
        AlertDialog.Builder(this).setTitle("Recover encryption keys").setMessage("Use the recovery key from your Matrix account. It is sent only to the local SDK to unlock encrypted secret storage.").setView(input).setNegativeButton("Cancel"){_,_->input.text.clear()}.setPositiveButton("Recover"){_,_->val key=input.text.toString();input.text.clear();engine.recover(key)}.show()
    }
    private fun playSound(resource:Int){
        val player=android.media.MediaPlayer.create(this,resource) ?: return
        player.setVolume(.55f,.55f);player.setOnCompletionListener{it.release()};player.setOnErrorListener{media,_,_->media.release();true};player.start()
    }
    private fun testNotification(){
        if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS),17);return}
        val manager=getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel("messages","Messages",NotificationManager.IMPORTANCE_DEFAULT))
        val intent=Intent(this,MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        val pending=PendingIntent.getActivity(this,0,intent,PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification=Notification.Builder(this,"messages").setSmallIcon(android.R.drawable.ic_dialog_email).setContentTitle("Shadow Messenger")
            .setContentText("Your notifications are ready.").setContentIntent(pending).setAutoCancel(true).setVisibility(Notification.VISIBILITY_PRIVATE).build()
        manager.notify(1,notification)
    }
}
