//! SDK-managed timelines, with one cancellable subscription per open conversation.
use std::sync::Arc;
use async_channel::Receiver;
use futures_util::StreamExt;
use matrix_sdk::{Client,ruma::{OwnedRoomId,events::room::message::{MessageType,RoomMessageEventContent}}};
use matrix_sdk_ui::timeline::{RoomExt,Timeline,TimelineItem,EventSendState};

#[derive(Clone)]
pub struct Message {
    pub id:String,
    pub sender:String,
    pub body:String,
    pub timestamp_ms:i64,
    pub state:&'static str,
    pub action:bool,
    pub own:bool,
    pub attachment:Option<Attachment>,
}
#[derive(Clone)]
pub struct Attachment {pub name:String,pub source:matrix_sdk::ruma::events::room::MediaSource}
pub const MAX_ATTACHMENT_BYTES:usize=25*1024*1024;
pub fn attachment_name(name:&str)->String{
    let name=name.rsplit(['/', '\\']).next().unwrap_or("attachment");
    let mut clean=String::new();
    for c in name.chars().filter(|c|!c.is_control()&&!matches!(c,'<'|'>'|':'|'"'|'|'|'?'|'*')){
        if clean.len()+c.len_utf8()>120{break;}clean.push(c);
    }
    let clean=clean.trim_matches([' ','.']);
    let stem=clean.split('.').next().unwrap_or("").to_ascii_uppercase();
    if clean.is_empty(){"attachment".into()}
    else if matches!(stem.as_str(),"CON"|"PRN"|"AUX"|"NUL"|"COM1"|"COM2"|"COM3"|"COM4"|"COM5"|"COM6"|"COM7"|"COM8"|"COM9"|"LPT1"|"LPT2"|"LPT3"|"LPT4"|"LPT5"|"LPT6"|"LPT7"|"LPT8"|"LPT9"){format!("attachment-{clean}")}
    else{clean.into()}
}
pub struct RoomTimeline {
    timeline:Arc<Timeline>,
    pub updates:Receiver<Vec<Message>>,
    pub typing:Option<tokio::sync::broadcast::Receiver<Vec<matrix_sdk::ruma::OwnedUserId>>>,
    _typing_guard:Option<matrix_sdk::event_handler::EventHandlerDropGuard>,
    task:tokio::task::JoinHandle<()>,
}
impl Drop for RoomTimeline {fn drop(&mut self){self.task.abort();}}
fn rows(items:impl Iterator<Item=Arc<TimelineItem>>,own:Option<&matrix_sdk::ruma::UserId>)->Vec<Message>{
    let mut messages=Vec::with_capacity(200);
    for item in items {
        let Some(event)=item.as_event() else{continue};
        if event.content().is_redacted(){continue;}
        let message=event.content().as_message();
        let action=message.is_some_and(|message|matches!(message.msgtype(),MessageType::Emote(_)));
        let attachment=message.and_then(|message|match message.msgtype(){
            MessageType::File(file)=>Some(Attachment{name:attachment_name(file.filename()),source:file.source.clone()}),
            MessageType::Image(file)=>Some(Attachment{name:attachment_name(&file.body),source:file.source.clone()}),
            MessageType::Audio(file)=>Some(Attachment{name:attachment_name(&file.body),source:file.source.clone()}),
            MessageType::Video(file)=>Some(Attachment{name:attachment_name(&file.body),source:file.source.clone()}),
            _=>None,
        });
        let body=match message{
            Some(message)=>message.body().chars().take(12_000).collect(),
            None if event.content().is_unable_to_decrypt()=>"Encrypted message: keys unavailable. Use Devices & security or Account recovery.".into(),
            // Room creation, membership and other state events are not chat
            // messages. Showing them as “Unsupported event” made a new room
            // look broken, so leave them out of the transcript.
            None=>continue,
        };
        let state=match event.send_state(){Some(EventSendState::NotSentYet{..})=>"Queued",Some(EventSendState::SendingFailed{..})=>"Not sent",Some(EventSendState::Sent{..})=>"Sent",None=>""};
        messages.push(Message{
            id:event.event_id().map(|id|id.to_string()).unwrap_or_default(),
            sender:event.sender().to_string(),
            body,
            timestamp_ms:i64::try_from(event.timestamp().0).unwrap_or(0),
            state,
            action,
            own:own.is_some_and(|own|own==event.sender()),
            attachment,
        });
    }
    messages.sort_by_key(|message|message.timestamp_ms);
    let excess=messages.len().saturating_sub(200);
    if excess>0{messages.drain(..excess);}
    messages
}

impl RoomTimeline {
    pub async fn open(client:&Client,id:&str)->Result<Self,String>{
        let id:OwnedRoomId=id.parse().map_err(|_|"Choose a conversation.")?;
        let room=client.get_room(&id).ok_or("Conversation unavailable.")?;
        let timeline=Arc::new(room.timeline().await.map_err(|_|"Could not open the conversation timeline.")?);
        timeline.paginate_backwards(50).await.map_err(|_|"The conversation opened, but its history could not be loaded.")?;
        let (mut items,stream)=timeline.subscribe().await;
        let (typing_guard,typing)=room.subscribe_to_typing_notifications();
        let own=client.user_id().map(ToOwned::to_owned);
        let (sender,updates)=async_channel::bounded(4);
        let _=sender.send(rows(items.iter().cloned(),own.as_deref())).await;
        let task=tokio::spawn(async move{
            let mut stream=Box::pin(stream);
            while let Some(changes)=stream.next().await{
                for change in changes{change.apply(&mut items);}
                if sender.send(rows(items.iter().cloned(),own.as_deref())).await.is_err(){break;}
            }
        });
        Ok(Self{timeline,updates,typing:Some(typing),_typing_guard:Some(typing_guard),task})
    }
    pub fn room_id(&self)->&str{self.timeline.room().room_id().as_str()}
    pub fn retry_pending(&self){self.timeline.room().send_queue().set_enabled(true);}
    pub async fn older_messages(&self)->Result<bool,String>{
        self.timeline.paginate_backwards(50).await.map_err(|_|"Older messages could not be loaded. Try again when connected.".into())
    }
    pub async fn encrypted(&self)->Result<bool,String>{self.timeline.room().latest_encryption_state().await.map(|state|state.is_encrypted()).map_err(|_|"The room encryption state could not be checked.".into())}
    pub async fn queue_message(&self,body:&str,allow_unencrypted:bool,action:bool)->Result<(),String>{
        if !self.encrypted().await?&&!allow_unencrypted{return Err("This room is not encrypted. Explicit permission is required before sending.".into());}
        shadow_messenger_core::validate_message(body).map_err(str::to_owned)?;
        let content=if action{RoomMessageEventContent::emote_plain(body)}else{RoomMessageEventContent::text_plain(body)};
        self.timeline.send(content.into()).await
            .map_err(|_|"The message could not be queued. Try again when connected.".to_owned())?;
        Ok(())
    }
    pub async fn send_attachment(&self,path:&str,allow_unencrypted:bool)->Result<(),String>{
        if !self.encrypted().await?&&!allow_unencrypted{return Err("This room is not encrypted. Explicit permission is required before sending.".into());}
        use tokio::io::AsyncReadExt;
        let path=std::path::Path::new(path);
        if !tokio::fs::metadata(path).await.map_err(|_|"The selected file could not be checked.")?.is_file(){return Err("Choose a regular file.".into());}
        let file=tokio::fs::File::open(path).await.map_err(|_|"The selected file could not be opened.")?;
        if !file.metadata().await.map_err(|_|"The selected file could not be checked.")?.is_file(){return Err("Choose a regular file.".into());}
        let mut data=Vec::new();file.take((MAX_ATTACHMENT_BYTES+1) as u64).read_to_end(&mut data).await.map_err(|_|"The selected file could not be read.")?;
        if data.len()>MAX_ATTACHMENT_BYTES{return Err("Choose an attachment no larger than 25 MiB.".into());}
        let name=attachment_name(path.file_name().and_then(|v|v.to_str()).unwrap_or("attachment"));
        self.timeline.room().send_attachment(name,&mime::APPLICATION_OCTET_STREAM,data,matrix_sdk::attachment::AttachmentConfig::new()).await
            .map_err(|_|"The attachment was not sent. Check the connection and try again.")?;
        Ok(())
    }
}

pub async fn download_attachment(client:&Client,source:matrix_sdk::ruma::events::room::MediaSource,path:&str)->Result<(),String>{
    use matrix_sdk::ruma::events::room::MediaSource;
    let uri=match &source{MediaSource::Plain(uri)=>uri,MediaSource::Encrypted(file)=>&file.url};
    let server=uri.server_name().map_err(|_|"Invalid attachment location.")?.as_str();
    let id=uri.media_id().map_err(|_|"Invalid attachment location.")?;
    let mut url=client.homeserver();
    if url.scheme()!="https"{return Err("Attachments require a secure homeserver connection.".into());}
    url.path_segments_mut().map_err(|_|"Invalid homeserver address.")?.clear().extend(["_matrix","client","v1","media","download",server,id]);
    let builder=matrix_sdk::reqwest::Client::builder().https_only(true).redirect(matrix_sdk::reqwest::redirect::Policy::none()).timeout(std::time::Duration::from_secs(90));
    #[cfg(test)]
    let builder=if let Ok(ca)=std::env::var("SHADOW_MESSENGER_TEST_CA"){
        if client.homeserver().as_str().trim_end_matches('/')!="https://localhost:18448"{return Err("Test CA is restricted to the local fixture.".into());}
        let certificate=matrix_sdk::reqwest::Certificate::from_pem(&std::fs::read(ca).map_err(|_|"Test CA unavailable.")?).map_err(|_|"Test CA invalid.")?;
        builder.add_root_certificate(certificate)
    }else{builder};
    let http=builder.build().map_err(|_|"Could not prepare a secure download.")?;
    let mut response=http.get(url).bearer_auth(client.access_token().ok_or("Sign in before downloading an attachment.")?).send().await
        .map_err(|_|"The attachment download could not start.")?.error_for_status().map_err(|_|"The homeserver rejected this attachment download.")?;
    if !response.status().is_success(){return Err("The homeserver redirected the attachment. Nothing was saved; this download route is not supported yet.".into());}
    if !response.status().is_success(){return Err("The homeserver redirected this download. No file was saved.".into());}
    if response.content_length().is_some_and(|size|size>MAX_ATTACHMENT_BYTES as u64){return Err("This attachment exceeds the 25 MiB download limit.".into());}
    let mut bytes=Vec::new();
    while let Some(chunk)=response.chunk().await.map_err(|_|"The attachment download was interrupted.")?{
        if chunk.len()>MAX_ATTACHMENT_BYTES.saturating_sub(bytes.len()){return Err("This attachment exceeds the 25 MiB download limit.".into());}
        bytes.extend_from_slice(&chunk);
    }
    let bytes=match source{
        MediaSource::Plain(_)=>bytes,
        MediaSource::Encrypted(file)=>{
            use std::io::Read;
            let mut cursor=std::io::Cursor::new(bytes);
            let mut reader=matrix_sdk_crypto::AttachmentDecryptor::new(&mut cursor,(*file).into()).map_err(|_|"The attachment encryption details are invalid.")?;
            let mut decrypted=Vec::new();reader.read_to_end(&mut decrypted).map_err(|_|"The attachment failed its encryption integrity check. Nothing was saved.")?;
            decrypted
        }
    };
    use tokio::io::AsyncWriteExt;
    let mut options=tokio::fs::OpenOptions::new();options.write(true).create_new(true);
    #[cfg(unix)] options.mode(0o600);
    let mut file=options.open(path).await.map_err(|_|"Could not create the saved file. Choose a new filename; existing files are never overwritten.")?;
    if file.write_all(&bytes).await.is_err()||file.flush().await.is_err(){drop(file);let _=tokio::fs::remove_file(path).await;return Err("The attachment could not be saved completely. Check available disk space.".into());}
    Ok(())
}

#[cfg(test)]
mod attachment_tests{
    #[test]
    fn remote_names_cannot_supply_paths_or_controls(){
        assert_eq!(super::attachment_name("../../secret.txt"),"secret.txt");
        assert_eq!(super::attachment_name("C:\\temp\\file.txt"),"file.txt");
        assert_eq!(super::attachment_name("\n..."),"attachment");
        assert!(super::attachment_name(&"x".repeat(1000)).len()<=120);
        assert!(super::attachment_name(&"字".repeat(1000)).len()<=120);
        assert_eq!(super::attachment_name("CON.txt"),"attachment-CON.txt");
    }
}
