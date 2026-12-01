//! Windows notification activation and per-user, per-session instance ownership.
use std::{collections::HashMap, hash::{Hash, Hasher}, sync::{atomic::{AtomicBool,AtomicU64,Ordering},Arc,OnceLock,mpsc},thread};
use windows::{core::{HSTRING,IInspectable},Data::Xml::Dom::XmlDocument,Foundation::TypedEventHandler,UI::Notifications::{ToastNotification,ToastNotificationManager},Win32::System::WinRT::{RoInitialize,RoUninitialize,RO_INIT_MULTITHREADED}};
use windows_sys::Win32::{Foundation::{CloseHandle,GetLastError,HANDLE,ERROR_ALREADY_EXISTS,WAIT_OBJECT_0,WAIT_TIMEOUT},System::{Threading::{CreateEventW,CreateMutexW,SetEvent,WaitForSingleObject},Registry::{RegCloseKey,RegCreateKeyExW,RegSetValueExW,HKEY_CURRENT_USER,KEY_SET_VALUE,REG_OPTION_NON_VOLATILE,REG_SZ}}};

const APP_ID:&str="org.shadowrealm_os.Messenger";
#[derive(Debug,Clone,PartialEq,Eq)]
pub enum Activation{Present,Room(String)}
pub enum Instance{Primary(InstanceGuard),Forwarded}
pub struct InstanceGuard{mutex:HANDLE,event:HANDLE,stop:Arc<AtomicBool>,listener:Option<thread::JoinHandle<()>>}
fn wide(value:&str)->Vec<u16>{value.encode_utf16().chain(Some(0)).collect()}
fn instance_name()->Result<String,String>{
    let profile=crate::platform::data_dir().ok_or("The Windows user profile is unavailable.")?;
    let mut hash=std::collections::hash_map::DefaultHasher::new();profile.hash(&mut hash);
    Ok(format!("Local\\ShadowMessenger-{:016x}{}",hash.finish(),if cfg!(test){"-test"}else{""}))
}
pub fn claim_instance(sender:async_channel::Sender<Activation>)->Result<Instance,String>{
    let name=instance_name()?;
    unsafe{
        // Creating the event first avoids a race when a second process starts immediately.
        let event=CreateEventW(std::ptr::null(),0,0,wide(&format!("{name}-activate")).as_ptr());
        if event.is_null(){return Err("Could not create the Messenger activation event.".into());}
        let mutex=CreateMutexW(std::ptr::null(),0,wide(&name).as_ptr());
        let existing=GetLastError()==ERROR_ALREADY_EXISTS;
        if mutex.is_null(){CloseHandle(event);return Err("Could not check the running Messenger instance.".into());}
        if existing{
            let sent=SetEvent(event)!=0;CloseHandle(event);CloseHandle(mutex);
            return if sent{Ok(Instance::Forwarded)}else{Err("Could not activate the running Messenger window.".into())};
        }
        let stop=Arc::new(AtomicBool::new(false));let stopped=stop.clone();let handle=event as usize;
        let listener=thread::spawn(move||{
            while !stopped.load(Ordering::Acquire){
                let result=WaitForSingleObject(handle as HANDLE,500);
                if result!=WAIT_OBJECT_0&&result!=WAIT_TIMEOUT{eprintln!("Messenger activation listener stopped unexpectedly.");break;}
                let signaled=result==WAIT_OBJECT_0;
                if signaled&&!stopped.load(Ordering::Acquire){let _=sender.try_send(Activation::Present);}
            }
        });
        Ok(Instance::Primary(InstanceGuard{mutex,event,stop,listener:Some(listener)}))
    }
}
impl Drop for InstanceGuard{
    fn drop(&mut self){
        self.stop.store(true,Ordering::Release);
        unsafe{SetEvent(self.event);}
        if let Some(listener)=self.listener.take(){let _=listener.join();}
        unsafe{CloseHandle(self.event);CloseHandle(self.mutex);}
    }
}

struct Notice{room:String,title:String,body:String,generation:u64}
enum NoticeCommand{Show(Notice),Withdraw(String),Clear}
static NOTICES:OnceLock<mpsc::SyncSender<NoticeCommand>>=OnceLock::new();
static NOTICE_GENERATION:AtomicU64=AtomicU64::new(0);
static CLEAR_REQUESTED:AtomicBool=AtomicBool::new(false);
fn limited_text(value:&str,count:usize)->String{value.chars().take(count).collect()}
fn clear_notices(active:&mut HashMap<String,ToastNotification>){
    if let Ok(notifier)=ToastNotificationManager::CreateToastNotifierWithId(&HSTRING::from(APP_ID)){
        for (_,toast) in active.drain(){let _=notifier.Hide(&toast);}
    }else{active.clear();}
    if let Ok(history)=ToastNotificationManager::History(){
        if history.ClearWithId(&HSTRING::from(APP_ID)).is_err(){eprintln!("Windows could not clear Messenger notification history.");}
    }
}
fn register_identity()->Result<(),String>{
    unsafe{
        let mut key=std::ptr::null_mut();
        let result=RegCreateKeyExW(HKEY_CURRENT_USER,wide(&format!("Software\\Classes\\AppUserModelId\\{APP_ID}")).as_ptr(),0,std::ptr::null(),REG_OPTION_NON_VOLATILE,KEY_SET_VALUE,std::ptr::null(),&mut key,std::ptr::null_mut());
        if result!=0{return Err("Could not register Messenger notifications for this user.".into());}
        let set=|name:&str,value:&str|{
            let encoded=wide(value);
            RegSetValueExW(key,wide(name).as_ptr(),0,REG_SZ,encoded.as_ptr() as *const u8,(encoded.len()*2) as u32)
        };
        let mut ok=set("DisplayName","Shadow Messenger")==0;
        if let Some(root)=crate::platform::bundle_dir(){
            let icon=root.join("share/icons/hicolor/128x128/apps/shadow-messenger-app.png");
            if icon.is_file(){ok&=set("IconUri",&icon.to_string_lossy())==0;}
        }
        RegCloseKey(key);
        if ok{Ok(())}else{Err("Could not finish registering Messenger notifications.".into())}
    }
}
fn xml_text(value:&str)->String{
    value.chars().filter(|ch|matches!(ch,'\t'|'\n'|'\r'|'\u{20}'..='\u{D7FF}'|'\u{E000}'..='\u{FFFD}'|'\u{10000}'..='\u{10FFFF}')).flat_map(|ch|match ch{'&'=>"&amp;".chars().collect::<Vec<_>>(),'<'=>"&lt;".chars().collect(),'>'=>"&gt;".chars().collect(),'"'=>"&quot;".chars().collect(),'\''=>"&apos;".chars().collect(),_=>vec![ch]}).collect()
}
fn activation_handler(room:String,generation:u64,tx:async_channel::Sender<Activation>)->TypedEventHandler<ToastNotification,IInspectable>{
    TypedEventHandler::new(move|_,_|{
        if generation!=NOTICE_GENERATION.load(Ordering::Acquire){return Ok(());}
        let activation=if room=="test"{Activation::Present}else{Activation::Room(room.clone())};
        let _=tx.try_send(activation);Ok(())
    })
}
fn show_notice(notice:Notice,sender:&async_channel::Sender<Activation>,active:&mut HashMap<String,ToastNotification>)->windows::core::Result<()>{
    let xml=XmlDocument::new()?;
    xml.LoadXml(&HSTRING::from(format!("<toast><visual><binding template=\"ToastGeneric\"><text>{}</text><text>{}</text></binding></visual><audio silent=\"true\"/></toast>",xml_text(&notice.title),xml_text(&notice.body))))?;
    let toast=ToastNotification::CreateToastNotification(&xml)?;
    toast.Activated(&activation_handler(notice.room.clone(),notice.generation,sender.clone()))?;
    let notifier=ToastNotificationManager::CreateToastNotifierWithId(&HSTRING::from(APP_ID))?;
    // Keep at most one toast per room and bound retained callback objects.
    if let Some(previous)=active.remove(&notice.room){let _=notifier.Hide(&previous);}
    if active.len()>=64{if let Some(key)=active.keys().next().cloned(){if let Some(previous)=active.remove(&key){let _=notifier.Hide(&previous);}}}
    notifier.Show(&toast)?;active.insert(notice.room,toast);Ok(())
}
pub fn start_notifications(sender:async_channel::Sender<Activation>){
    let (tx,rx)=mpsc::sync_channel::<NoticeCommand>(64);
    if NOTICES.set(tx).is_err(){return;}
    thread::spawn(move||{
        unsafe{if RoInitialize(RO_INIT_MULTITHREADED).is_err(){eprintln!("Windows notification runtime is unavailable.");return;}}
        if register_identity().is_ok(){
            let mut active=HashMap::new();
            while let Ok(command)=rx.recv(){
                if CLEAR_REQUESTED.swap(false,Ordering::AcqRel){clear_notices(&mut active);}
                match command{
                NoticeCommand::Show(notice)=>{if notice.generation!=NOTICE_GENERATION.load(Ordering::Acquire){continue;}if show_notice(notice,&sender,&mut active).is_err(){eprintln!("Windows could not display a Messenger notification.");}},
                NoticeCommand::Clear=>{},
                NoticeCommand::Withdraw(room)=>{if let Some(toast)=active.remove(&room){if let Ok(notifier)=ToastNotificationManager::CreateToastNotifierWithId(&HSTRING::from(APP_ID)){let _=notifier.Hide(&toast);}}}
            }}
        }else{eprintln!("Messenger could not register its Windows notification identity.");}
        unsafe{RoUninitialize();}
    });
}
pub fn notify(room:&str,title:&str,body:&str){
    if let Some(sender)=NOTICES.get(){let _=sender.try_send(NoticeCommand::Show(Notice{room:room.to_owned(),title:limited_text(title,120),body:limited_text(body,320),generation:NOTICE_GENERATION.load(Ordering::Acquire)})).map_err(|_|eprintln!("Messenger notification could not be queued."));}
}

pub fn withdraw(room:&str){if let Some(sender)=NOTICES.get(){let _=sender.try_send(NoticeCommand::Withdraw(room.to_owned()));}}

pub fn withdraw_all(){
    NOTICE_GENERATION.fetch_add(1,Ordering::AcqRel);
    CLEAR_REQUESTED.store(true,Ordering::Release);
    // A full queue already guarantees the worker wakes and observes the clear flag.
    if let Some(sender)=NOTICES.get(){let _=sender.try_send(NoticeCommand::Clear);}
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn notification_content_is_xml_text(){
        assert_eq!(xml_text("<&>\"'\0\u{FFFE}\u{FFFF}"),"&lt;&amp;&gt;&quot;&apos;");
        assert_eq!(xml_text("A\nB"),"A\nB");
    }
    #[test]fn toast_activation_routes_without_accessing_gtk_from_callback_thread(){
        let(tx,rx)=async_channel::bounded(4);
        activation_handler("!room:example.test".into(),NOTICE_GENERATION.load(Ordering::Acquire),tx.clone()).Invoke(None,None).unwrap();
        assert_eq!(rx.try_recv().unwrap(),Activation::Room("!room:example.test".into()));
        activation_handler("test".into(),NOTICE_GENERATION.load(Ordering::Acquire),tx).Invoke(None,None).unwrap();
        assert_eq!(rx.try_recv().unwrap(),Activation::Present);
    }
    #[test]fn notification_text_limits_are_unicode_safe(){
        let text="\u{1F6E1}".repeat(500);
        assert_eq!(limited_text(&text,120).chars().count(),120);
        assert_eq!(limited_text(&text,320).chars().count(),320);
        assert_eq!(limited_text("short",120),"short");
    }
    #[test]fn stale_notification_callback_is_ignored(){
        let(tx,rx)=async_channel::bounded(4);
        let stale=NOTICE_GENERATION.load(Ordering::Acquire).wrapping_sub(1);
        activation_handler("!old:example.test".into(),stale,tx).Invoke(None,None).unwrap();
        assert!(rx.try_recv().is_err());
    }
    #[test]fn second_instance_forwards_to_first(){
        let(tx,rx)=async_channel::bounded(4);
        let first=claim_instance(tx.clone()).unwrap();let Instance::Primary(_guard)=first else{panic!("isolated test already running")};
        assert!(matches!(claim_instance(tx).unwrap(),Instance::Forwarded));
        let deadline=std::time::Instant::now()+std::time::Duration::from_secs(3);
        loop{if let Ok(event)=rx.try_recv(){assert_eq!(event,Activation::Present);break;}assert!(std::time::Instant::now()<deadline);thread::sleep(std::time::Duration::from_millis(20));}
    }
}
