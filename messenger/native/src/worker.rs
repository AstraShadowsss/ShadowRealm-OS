//! One account worker owns the session; GTK never blocks on network or keyring work.
use async_channel::{Sender,Receiver};
use shadow_messenger_core::{Connection,Presence};
use std::sync::{Arc,atomic::{AtomicBool,Ordering}};
use zeroize::Zeroizing;
use crate::matrix::Session;

pub enum Command {
    Login {server:String,username:String,password:Zeroizing<String>},
    Register {server:String,username:String,password:Zeroizing<String>,token:Option<Zeroizing<String>>},
    Restore,
    Refresh,
    OpenRoom(String),
    LoadOlder,
    Send{room_id:String,body:String,allow_unencrypted:bool,action:bool},
    SendAttachment{room_id:String,path:String,allow_unencrypted:bool},
    DownloadAttachment{source:matrix_sdk::ruma::events::room::MediaSource,path:String},
    RetryPending,
    SetStatus{presence:Presence,message:String},
    Buddies,
    Typing{room_id:String,typing:bool},
    Invitations,
    RespondInvitation{room_id:String,accept:bool},
    CreateConversation{name:String,people:String},
    Invite{room_id:String,people:String},
    SetAvatar{path:String},
    Devices,
    RecoveryStatus,
    EnableRecovery(Option<Zeroizing<String>>),
    RestoreRecovery(Zeroizing<String>),
    IncomingVerification{for_device:String,request:matrix_sdk::encryption::verification::VerificationRequest,peer_device:String},
    AcceptVerification(String),
    VerifyDevice{user_id:String,device_id:String},
    VerificationTick(String),
    ConfirmVerification(String),
    CancelVerification(String),
    #[cfg(test)]
    InspectClient(Sender<matrix_sdk::Client>),
    Logout,
}
pub enum Event {
    Connected{user_id:String,display_name:String},
    Invitations(Vec<crate::conversations::Invitation>),
    ConversationAction(String),
    ConversationCreated{room_id:String,message:String},
    Avatar{bytes:Vec<u8>},
    RecoveryStatus{message:String,can_create:bool},
    RecoveryKey(Zeroizing<String>),
    RecoveryRestored,
    Devices{user_id:String,devices:Vec<crate::verification::DeviceInfo>},
    Verification{flow_id:String,state:crate::verification::State},
    Status{presence:Presence,message:String},
    Incoming{room_id:String,sender:String,body:String,id:String},
    Buddies{own_user:String,own_presence:Presence,own_message:String,buddies:Vec<shadow_messenger_core::Buddy>},
    Typing{room_id:String,users:Vec<String>},
    Queued{room_id:String,body:String},
    RoomSecurity{room_id:String,encrypted:bool},
    Rooms(Vec<Connection>),
    SignedOut,
    Timeline{room_id:String,messages:Vec<crate::timeline::Message>},
    Error(String),
}
pub fn start()->(Sender<Command>,Receiver<Event>){
    let (commands,requests)=async_channel::bounded(8);
    let (events,updates)=async_channel::bounded(16);
    let internal_commands=commands.clone();
    std::thread::Builder::new().name("Messenger account".into()).spawn(move||{
        let runtime=match tokio::runtime::Builder::new_multi_thread().worker_threads(2).thread_name("Messenger IO").enable_all().build(){
            Ok(runtime)=>runtime,
            Err(_)=>{let _=events.send_blocking(Event::Error("The account worker could not start.".into()));return;}
        };
        runtime.block_on(async move {
            let mut session:Option<Session>=None;
            let mut status=(Presence::Online,String::new());
            let mut verification:Option<crate::verification::VerificationFlow>=None;
            let mut verification_tasks:Vec<tokio::task::JoinHandle<()>>=Vec::new();
            let mut sas_observed=false;

            let mut sync_task:Option<tokio::task::JoinHandle<()>>=None;
            let mut timeline:Option<crate::timeline::RoomTimeline>=None;
            let mut forward:Option<tokio::task::JoinHandle<()>>=None;
            let mut typing_forward:Option<tokio::task::JoinHandle<()>>=None;
            while let Ok(command)=requests.recv().await {
                if sync_task.as_ref().is_some_and(|task|task.is_finished()){sync_task=None;}
                let result:Result<(),String>=async {
                    match command {
                        Command::Login{server,username,password}=>{
                            if session.is_some(){return Err("Sign out before adding another account.".into());}
                            session=Some(Session::login(server,username,password).await?);
                            let account=session.as_ref().unwrap();
                            let display_name=account.client().account().get_display_name().await.ok().flatten()
                                .unwrap_or_else(||shadow_messenger_core::display_name(account.client().user_id().map(|user|user.as_str()).unwrap_or("")));
                            if status.0!=Presence::Online||!status.1.is_empty(){
                                let _=account.client().set_presence(crate::contacts::matrix_presence(status.0),(!status.1.is_empty()).then(||status.1.clone()),true).await;
                            }
                            let _=events.send(Event::Connected{user_id:account.client().user_id().map(ToString::to_string).unwrap_or_default(),display_name}).await;
                            let _=events.send(Event::Status{presence:status.0,message:status.1.clone()}).await;
                            send_avatar(account, &events).await;
                            let rooms=account.connections().await?;
                            let _=events.send(Event::Rooms(rooms)).await;
                        }
                        Command::Register{server,username,password,token}=>{
                            if session.is_some(){return Err("Sign out before adding another account.".into());}
                            session=Some(Session::register(server,username,password,token).await?);
                            let account=session.as_ref().unwrap();
                            let display_name=account.client().account().get_display_name().await.ok().flatten()
                                .unwrap_or_else(||shadow_messenger_core::display_name(account.client().user_id().map(|user|user.as_str()).unwrap_or("")));
                            if status.0!=Presence::Online||!status.1.is_empty(){
                                let _=account.client().set_presence(crate::contacts::matrix_presence(status.0),(!status.1.is_empty()).then(||status.1.clone()),true).await;
                            }
                            let _=events.send(Event::Connected{user_id:account.client().user_id().map(ToString::to_string).unwrap_or_default(),display_name}).await;
                            let _=events.send(Event::Status{presence:status.0,message:status.1.clone()}).await;
                            send_avatar(account, &events).await;
                            let rooms=account.connections().await?;
                            let _=events.send(Event::Rooms(rooms)).await;
                        }
                        Command::Restore=>{
                            if session.is_none(){session=Session::restore().await?;}
                            if let Some(account)=session.as_ref(){
                                let display_name=account.client().account().get_display_name().await.ok().flatten()
                                    .unwrap_or_else(||shadow_messenger_core::display_name(account.client().user_id().map(|user|user.as_str()).unwrap_or("")));
                                if status.0!=Presence::Online||!status.1.is_empty(){
                                    let _=account.client().set_presence(crate::contacts::matrix_presence(status.0),(!status.1.is_empty()).then(||status.1.clone()),true).await;
                                }
                                let _=events.send(Event::Connected{user_id:account.client().user_id().map(ToString::to_string).unwrap_or_default(),display_name}).await;
                                let _=events.send(Event::Status{presence:status.0,message:status.1.clone()}).await;
                                send_avatar(account, &events).await;
                                let _=events.send(Event::Rooms(account.connections().await?)).await;
                            }else{let _=events.send(Event::SignedOut).await;}
                        }
                        Command::Refresh=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            let _=events.send(Event::Rooms(account.connections().await?)).await;
                        }
                        Command::OpenRoom(room_id)=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            let mut opened=crate::timeline::RoomTimeline::open(account.client(),&room_id).await?;
                            let _=events.send(Event::RoomSecurity{room_id:room_id.clone(),encrypted:opened.encrypted().await?}).await;
                            if let Some(task)=forward.take(){task.abort();}
                            if let Some(task)=typing_forward.take(){task.abort();}
                            if let Some(mut typing)=opened.typing.take(){
                                let events=events.clone();let room_id=room_id.clone();
                                typing_forward=Some(tokio::spawn(async move{
                                    loop{match typing.recv().await{
                                        Ok(users)=>{let users=users.iter().map(ToString::to_string).collect();if events.send(Event::Typing{room_id:room_id.clone(),users}).await.is_err(){break;}},
                                        Err(tokio::sync::broadcast::error::RecvError::Lagged(_))=>continue,
                                        Err(_)=>break,
                                    }}
                                }));
                            }
                            let messages=opened.updates.clone();let events=events.clone();
                            forward=Some(tokio::spawn(async move{
                                while let Ok(messages)=messages.recv().await{
                                    if events.send(Event::Timeline{room_id:room_id.clone(),messages}).await.is_err(){break;}
                                }
                            }));
                            timeline=Some(opened);
                        }
                        Command::LoadOlder=>{
                            timeline.as_ref().ok_or("Choose a conversation first.")?.older_messages().await?;
                        }
                        Command::Send{room_id,body,allow_unencrypted,action}=>{
                            let opened=timeline.as_ref().ok_or("Choose a conversation first.")?;
                            if opened.room_id()!=room_id{return Err("The selected conversation changed. Your draft was kept.".into());}
                            opened.queue_message(&body,allow_unencrypted,action).await?;let _=events.send(Event::Queued{room_id,body}).await;
                        }
                        Command::RetryPending=>{
                            timeline.as_ref().ok_or("Choose a conversation first.")?.retry_pending();
                        }
                        Command::SendAttachment{room_id,path,allow_unencrypted}=>{
                            let opened=timeline.as_ref().ok_or("Choose a conversation first.")?;
                            if opened.room_id()!=room_id{return Err("The selected conversation changed. Choose the attachment again.".into());}
                            opened.send_attachment(&path,allow_unencrypted).await?;
                            let _=events.send(Event::ConversationAction("Attachment sent.".into())).await;
                        }
                        Command::DownloadAttachment{source,path}=>{
                            let client=session.as_ref().ok_or("Sign in first.")?.client();
                            crate::timeline::download_attachment(client,source,&path).await?;
                            let _=events.send(Event::ConversationAction("Attachment saved. Open it only if you trust its sender.".into())).await;
                        }
                        Command::SetStatus{presence,message}=>{
                            let message=shadow_messenger_core::validate_status(&message).map_err(str::to_owned)?.to_owned();
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            account.client().set_presence(crate::contacts::matrix_presence(presence),(!message.is_empty()).then(||message.clone()),true).await
                                .map_err(|_|"Your status could not be published. Check the connection and try again.")?;
                            status=(presence,message.clone());
                            let _=events.send(Event::Status{presence,message}).await;
                        }
                        Command::Buddies=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            let list=crate::contacts::buddies(account.client(),status.0,&status.1).await?;
                            let _=events.send(Event::Buddies{own_user:list.own_user,own_presence:list.own_presence,own_message:list.own_message,buddies:list.buddies}).await;
                        }
                        Command::Typing{room_id,typing}=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            if let Ok(id)=room_id.parse::<matrix_sdk::ruma::OwnedRoomId>(){
                                if let Some(room)=account.client().get_room(&id){let _=room.typing_notice(typing).await;}
                            }
                        }
                        Command::Invitations=>{
                            let client=session.as_ref().ok_or("Sign in first.")?.client();let _=events.send(Event::Invitations(crate::conversations::invitations(client).await)).await;
                        }
                        Command::RespondInvitation{room_id,accept}=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;crate::conversations::respond(account.client(),&room_id,accept).await?;
                            let _=events.send(Event::Invitations(crate::conversations::invitations(account.client()).await)).await;
                            let _=events.send(Event::Rooms(account.connections().await?)).await;
                            let _=events.send(Event::ConversationAction(if accept{"Invitation accepted."}else{"Invitation declined."}.into())).await;
                        }
                        Command::CreateConversation{name,people}=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;let (room_id,message)=crate::conversations::create(account.client(),&name,&people).await?;
                            let _=events.send(Event::Rooms(account.connections().await?)).await;let _=events.send(Event::ConversationCreated{room_id,message}).await;
                        }
                        Command::Invite{room_id,people}=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;let message=crate::conversations::invite(account.client(),&room_id,&people).await?;
                            let _=events.send(Event::ConversationAction(message)).await;
                        }
                        Command::SetAvatar{path}=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            let data=tokio::fs::read(&path).await.map_err(|_|"That picture could not be read.")?;
                            if data.len()>2*1024*1024{return Err("Choose a display picture smaller than 2 MB.".into());}
                            let extension=std::path::Path::new(&path).extension().and_then(|value|value.to_str()).unwrap_or_default().to_ascii_lowercase();
                            let mime=match extension.as_str(){"png"=>"image/png","jpg"|"jpeg"=>"image/jpeg","webp"=>"image/webp","gif"=>"image/gif",_=>return Err("Use a PNG, JPEG, WebP or GIF picture.".into())};
                            let mime=mime.parse::<mime::Mime>().map_err(|_|"That picture type is not supported.")?;
                            account.client().account().upload_avatar(&mime,data.clone()).await.map_err(|_|"The picture could not be uploaded. Check the connection and try again.")?;
                            let _=events.send(Event::Avatar{bytes:data}).await;
                            let _=events.send(Event::ConversationAction("Display picture updated.".into())).await;
                        }
                        Command::RecoveryStatus=>{
                            let client=session.as_ref().ok_or("Sign in first.")?.client();
                            use matrix_sdk::encryption::recovery::RecoveryState;
                            let (message,can_create)=match crate::recovery::state(client){
                                RecoveryState::Unknown=>("Recovery status is not ready. Wait for account sync, then refresh.",false),
                                RecoveryState::Disabled=>("Recovery is not configured for this account. Set it up here, or restore an existing key if you already have one.",true),
                                RecoveryState::Incomplete=>("This account has recovery. Restore the existing key to unlock encrypted history on this device.",false),
                                RecoveryState::Enabled=>("Recovery is enabled on this device. Keep your existing key in a safe place.",false),
                            };let _=events.send(Event::RecoveryStatus{message:message.into(),can_create}).await;
                        }
                        Command::EnableRecovery(password)=>{
                            let client=session.as_ref().ok_or("Sign in first.")?.client();
                            let key=crate::recovery::enable_with_password(client,password).await?;
                            let _=events.send(Event::RecoveryKey(key)).await;
                            tokio::time::timeout(std::time::Duration::from_secs(30),crate::recovery::wait_for_upload(client)).await
                                .map_err(|_|"Keep your recovery key. Backup upload is still pending; keep this device available and check your connection.")??;
                            let _=events.send(Event::RecoveryStatus{message:"Encrypted key backup uploaded. Save your recovery key somewhere safe before closing.".into(),can_create:false}).await;
                        }
                        Command::RestoreRecovery(key)=>{
                            let client=session.as_ref().ok_or("Sign in first.")?.client();crate::recovery::restore_key(client,key).await?;
                            let _=events.send(Event::RecoveryRestored).await;
                        }
                        Command::Devices=>{
                            let account=session.as_ref().ok_or("Sign in first.")?;
                            let (user_id,devices)=crate::verification::own_devices(account.client()).await?;
                            let _=events.send(Event::Devices{user_id,devices}).await;
                        }
                        Command::IncomingVerification{for_device,request,peer_device}=>{
                            let Some(account)=session.as_ref().filter(|account|account.client().device_id().is_some_and(|device|device.as_str()==for_device)) else{return Ok(())};
                            if verification.as_ref().is_some_and(|flow|!matches!(flow.state(),crate::verification::State::Verified|crate::verification::State::Cancelled)){
                                request.cancel().await.map_err(|_|"Another verification is active; the incoming request could not be declined.")?;return Ok(());
                            }
                            for task in verification_tasks.drain(..){task.abort();}sas_observed=false;
                            let flow=crate::verification::VerificationFlow::incoming(account.client(),request,peer_device);
                            verification_tasks.push(observe_request(&flow,internal_commands.clone()));
                            let _=events.send(Event::Verification{flow_id:flow.flow_id().to_owned(),state:flow.state()}).await;verification=Some(flow);
                        }
                        Command::AcceptVerification(id)=>{
                            let flow=verification.as_mut().filter(|flow|flow.flow_id()==id).ok_or("This verification is no longer active.")?;
                            flow.accept_pending().await?;let _=internal_commands.try_send(Command::VerificationTick(id));
                        }
                        Command::VerifyDevice{user_id,device_id}=>{
                            if verification.as_ref().is_some_and(|flow|!matches!(flow.state(),crate::verification::State::Verified|crate::verification::State::Cancelled)){return Err("Finish or cancel the current verification first.".into());}
                            for task in verification_tasks.drain(..){task.abort();}sas_observed=false;
                            let user:matrix_sdk::ruma::OwnedUserId=user_id.parse().map_err(|_|"Invalid Matrix account.")?;
                            let device:matrix_sdk::ruma::OwnedDeviceId=device_id.into();
                            let flow=crate::verification::VerificationFlow::request(session.as_ref().ok_or("Sign in first.")?.client(),&user,&device).await?;
                            let request=flow.request_handle();let tx=internal_commands.clone();let id=flow.flow_id().to_owned();
                            verification_tasks.push(tokio::spawn(async move{use futures_util::StreamExt;let mut changes=Box::pin(request.changes());while changes.next().await.is_some(){if tx.send(Command::VerificationTick(id.clone())).await.is_err(){break;}}}));
                            let _=events.send(Event::Verification{flow_id:flow.flow_id().to_owned(),state:flow.state()}).await;
                            verification=Some(flow);
                        }
                        Command::VerificationTick(id)=>{
                            let Some(flow)=verification.as_mut().filter(|flow|flow.flow_id()==id) else{return Ok(())};
                            let mut state=flow.refresh().await?;
                            if state==crate::verification::State::Ready&&flow.sas_handle().is_none()&&flow.request_handle().we_started(){flow.start_numbers().await?;state=flow.state();}
                            if !sas_observed{if let Some(sas)=flow.sas_handle(){let tx=internal_commands.clone();let id=id.clone();verification_tasks.push(tokio::spawn(async move{use futures_util::StreamExt;let mut changes=Box::pin(sas.changes());while changes.next().await.is_some(){if tx.send(Command::VerificationTick(id.clone())).await.is_err(){break;}}}));sas_observed=true;}}
                            if matches!(state,crate::verification::State::Verified|crate::verification::State::Cancelled){for task in verification_tasks.drain(..){task.abort();}}
                            #[cfg(test)] eprintln!("Verification worker state: {}",match state{crate::verification::State::Requested{..}=>"requested",crate::verification::State::Waiting=>"waiting",crate::verification::State::Ready=>"ready",crate::verification::State::Compare(_)=>"comparison",crate::verification::State::Verified=>"verified",crate::verification::State::Cancelled=>"cancelled"});
                            let verified=state==crate::verification::State::Verified;
                            let _=events.send(Event::Verification{flow_id:id,state}).await;
                            if verified{if let Some(account)=session.as_ref(){if let Ok((user_id,devices))=crate::verification::own_devices(account.client()).await{let _=events.send(Event::Devices{user_id,devices}).await;}}}
                        }
                        Command::ConfirmVerification(id)=>{
                            let flow=verification.as_ref().filter(|flow|flow.flow_id()==id).ok_or("This verification is no longer active.")?;
                            flow.confirm_match().await?;
                        }
                        Command::CancelVerification(id)=>{
                            let flow=verification.as_ref().filter(|flow|flow.flow_id()==id).ok_or("This verification is no longer active.")?;
                            flow.cancel().await?;let _=events.send(Event::Verification{flow_id:id,state:crate::verification::State::Cancelled}).await;
                            for task in verification_tasks.drain(..){task.abort();}
                        }
                        #[cfg(test)]
                        Command::InspectClient(reply)=>{
                            if std::env::var("SHADOW_MESSENGER_ISOLATED_KEYRING_TEST").as_deref()!=Ok("1"){return Err("Client inspection is restricted to isolated tests.".into());}
                            reply.send(session.as_ref().ok_or("Sign in first.")?.client().clone()).await.map_err(|_|"The isolated test receiver closed.")?;
                        }
                        Command::Logout=>{
                            if let Some(account)=session.as_ref(){account.logout().await?;}
                            if let Some(task)=forward.take(){task.abort();}if let Some(task)=typing_forward.take(){task.abort();}if let Some(task)=sync_task.take(){task.abort();}for task in verification_tasks.drain(..){task.abort();}verification=None;timeline=None;session=None;status=(Presence::Online,String::new());let _=events.send(Event::SignedOut).await;
                        }
                    }
                    Ok(())
                }.await;
                if sync_task.is_none(){if let Some(account)=session.as_ref(){sync_task=Some(start_sync(account.clone(),events.clone(),internal_commands.clone()));}}
                if let Err(message)=result{if events.send(Event::Error(message)).await.is_err(){break;}}
            }
        });
    }).expect("Messenger account worker");
    (commands,updates)
}

async fn send_avatar(account:&Session,events:&Sender<Event>){
    if let Ok(Some(bytes))=account.client().account().get_avatar(matrix_sdk::media::MediaFormat::File).await{
        if !bytes.is_empty(){let _=events.send(Event::Avatar{bytes}).await;}
    }
}

fn start_sync(account:Session,events:Sender<Event>,commands:Sender<Command>)->tokio::task::JoinHandle<()>{
    tokio::spawn(async move{
        let client=account.client().clone();let updates=events.clone();
        let synced=Arc::new(AtomicBool::new(false));
        let handler_events=events.clone();let handler_synced=synced.clone();
        let own=client.user_id().map(ToOwned::to_owned);
        let messages=client.add_event_handler(move|event:matrix_sdk::ruma::events::room::message::OriginalSyncRoomMessageEvent,room:matrix_sdk::Room|{
            let events=handler_events.clone();let synced=handler_synced.clone();let own=own.clone();
            async move{
                // The initial sync contains history, not new messages. The
                // callback below flips this after that first response.
                if !synced.load(Ordering::Relaxed)||own.as_ref()==Some(&event.sender){return;}
                let body:String=event.content.body().chars().take(4_000).collect();
                let _=events.send(Event::Incoming{room_id:room.room_id().to_string(),sender:event.sender.to_string(),body,id:event.event_id.to_string()}).await;
            }
        });let _message_guard=client.event_handler_drop_guard(messages);
        let handler_client=client.clone();let handle=client.add_event_handler(move|event:matrix_sdk::ruma::events::key::verification::request::ToDeviceKeyVerificationRequestEvent|{
            let client=handler_client.clone();let commands=commands.clone();async move{
                if let (Some(device),Some(request))=(client.device_id(),client.encryption().get_verification_request(&event.sender,event.content.transaction_id.as_str()).await){
                    if request.we_started(){return;}
                    let _=commands.send(Command::IncomingVerification{for_device:device.to_string(),request,peer_device:event.content.from_device.to_string()}).await;
                }
            }
        });let _handler_guard=client.event_handler_drop_guard(handle);
        // Incoming SAS requests require a cached sending device. Load our
        // device list before syncing instead of waiting for the Devices page.
        if let Some(user)=client.user_id(){
            if client.encryption().request_user_identity(user).await.is_err(){
                let _=events.send(Event::Error("Device keys could not be refreshed. Open Devices & security and refresh before starting verification.".into())).await;
            }
        }
        let result=client.sync_with_callback(matrix_sdk::config::SyncSettings::default().timeout(std::time::Duration::from_secs(30)),move |_|{
            let account=account.clone();let updates=updates.clone();let synced=synced.clone();
            async move{
                match account.connections().await{
                    Ok(rooms)=>if updates.send(Event::Rooms(rooms)).await.is_err(){return matrix_sdk::LoopCtrl::Break;},
                    Err(message)=>{let _=updates.send(Event::Error(message)).await;}
                }
                if updates.send(Event::Invitations(crate::conversations::invitations(account.client()).await)).await.is_err(){return matrix_sdk::LoopCtrl::Break;}
                synced.store(true,Ordering::Relaxed);
                matrix_sdk::LoopCtrl::Continue
            }
        }).await;
        if result.is_err(){let _=events.send(Event::Error("Conversation sync stopped. Restore the saved account to reconnect.".into())).await;}
    })
}

fn observe_request(flow:&crate::verification::VerificationFlow,commands:Sender<Command>)->tokio::task::JoinHandle<()>{
    let request=flow.request_handle();let id=flow.flow_id().to_owned();tokio::spawn(async move{use futures_util::StreamExt;let mut changes=Box::pin(request.changes());while changes.next().await.is_some(){if commands.send(Command::VerificationTick(id.clone())).await.is_err(){break;}}})
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::verification::{State,VerificationFlow};
    use std::time::Duration;

    struct Cleanup {commands:Sender<Command>,events:Receiver<Event>}
    impl Drop for Cleanup {fn drop(&mut self){self.commands.close();self.events.close();}}

    async fn state_for(events:&Receiver<Event>,id:&str)->State{
        loop{match events.recv().await.unwrap(){
            Event::Verification{flow_id,state} if flow_id==id=>return state,
            Event::Error(message)=>panic!("Worker verification error: {message}"),
            _=>{}
        }}
    }

    #[tokio::test(flavor="multi_thread",worker_threads=2)]
    #[ignore = "requires the isolated TLS Matrix fixture and disposable credential namespace"]
    async fn incoming_verification_routes_through_account_worker(){
        assert_eq!(std::env::var("SHADOW_MESSENGER_ISOLATED_KEYRING_TEST").as_deref(),Ok("1"));
        assert!(std::env::var("SHADOW_MESSENGER_TEST_NAMESPACE").unwrap().starts_with("acceptance-"));
        tokio::time::timeout(Duration::from_secs(120),async{
            let fixture:serde_json::Value=serde_json::from_slice(&std::fs::read(std::env::var("SHADOW_MESSENGER_MATRIX_FIXTURE").unwrap()).unwrap()).unwrap();
            let server=fixture["server"].as_str().unwrap();let username=fixture["username"].as_str().unwrap();let password=fixture["password"].as_str().unwrap();
            let (commands,events)=start();let _cleanup=Cleanup{commands:commands.clone(),events:events.clone()};
            commands.send(Command::Login{server:server.into(),username:username.into(),password:Zeroizing::new(password.into())}).await.unwrap();
            loop{match events.recv().await.unwrap(){Event::Connected{..}=>break,Event::Error(message)=>panic!("Worker login failed: {message}"),_=>{}}}
            let (client_tx,client_rx)=async_channel::bounded(1);commands.send(Command::InspectClient(client_tx)).await.unwrap();
            let worker=client_rx.recv().await.unwrap();
            let peer=crate::persistence::client_builder(server).unwrap().build().await.unwrap();
            peer.matrix_auth().login_username(username,password).send().await.unwrap();
            peer.sync_once(matrix_sdk::config::SyncSettings::default()).await.unwrap();
            let syncing=peer.clone();let peer_sync=tokio::spawn(async move{syncing.sync(matrix_sdk::config::SyncSettings::default().timeout(Duration::from_secs(1))).await});
            let _=peer.encryption().request_user_identity(worker.user_id().unwrap()).await.unwrap();
            loop{
                if peer.encryption().get_device(worker.user_id().unwrap(),worker.device_id().unwrap()).await.unwrap().is_some(){break;}
                tokio::time::sleep(Duration::from_millis(100)).await;
            }
            // The receiver must learn a newly logged-in peer through its own
            // normal sync/key-query processing, without a test-side query.
            loop{
                if worker.encryption().get_device(peer.user_id().unwrap(),peer.device_id().unwrap()).await.unwrap().is_some(){break;}
                tokio::time::sleep(Duration::from_millis(100)).await;
            }
            eprintln!("incoming worker stage: devices available");

            let mut cancelled=VerificationFlow::request(&peer,worker.user_id().unwrap(),worker.device_id().unwrap()).await.unwrap();
            let cancel_id=cancelled.flow_id().to_owned();
            assert!(matches!(state_for(&events,&cancel_id).await,State::Requested{..}));
            assert!(cancelled.confirm_match().await.is_err());
            commands.send(Command::CancelVerification(cancel_id.clone())).await.unwrap();
            assert!(state_for(&events,&cancel_id).await==State::Cancelled);
            while cancelled.refresh().await.unwrap()!=State::Cancelled{tokio::time::sleep(Duration::from_millis(50)).await;}
            assert!(!peer.encryption().get_device(worker.user_id().unwrap(),worker.device_id().unwrap()).await.unwrap().unwrap().is_verified());
            eprintln!("incoming worker stage: cancellation without trust");

            let mut outgoing=VerificationFlow::request(&peer,worker.user_id().unwrap(),worker.device_id().unwrap()).await.unwrap();
            let id=outgoing.flow_id().to_owned();
            assert!(matches!(state_for(&events,&id).await,State::Requested{..}));
            commands.send(Command::AcceptVerification(id.clone())).await.unwrap();
            eprintln!("incoming worker stage: request accepted");
            let mut started=false;let mut worker_numbers=None;let mut tick=tokio::time::interval(Duration::from_millis(50));
            loop{
                tokio::select!{
                    event=events.recv()=>match event.unwrap(){
                        Event::Verification{flow_id,state:State::Compare(numbers)} if flow_id==id=>worker_numbers=Some(numbers),
                        Event::Verification{flow_id,state:State::Cancelled} if flow_id==id=>panic!("Incoming worker flow was cancelled unexpectedly"),
                        Event::Error(message)=>panic!("Incoming worker error: {message}"),
                        _=>{}
                    },
                    _=tick.tick()=>{
                        let state=outgoing.refresh().await.unwrap();
                        if state==State::Ready&&!started{outgoing.start_numbers().await.unwrap();started=true;}
                        if let State::Compare(numbers)=state{if let Some(worker_numbers)=worker_numbers{assert_eq!(numbers,worker_numbers);break;}}
                    }
                }
            }
            eprintln!("incoming worker stage: matching comparison numbers");
            commands.send(Command::ConfirmVerification(id.clone())).await.unwrap();outgoing.confirm_match().await.unwrap();
            loop{if state_for(&events,&id).await==State::Verified{break;}}
            while outgoing.refresh().await.unwrap()!=State::Verified{tokio::time::sleep(Duration::from_millis(50)).await;}
            tokio::time::timeout(Duration::from_secs(10),async{
                loop{
                    let a=worker.encryption().get_device(peer.user_id().unwrap(),peer.device_id().unwrap()).await.unwrap().unwrap().is_verified();
                    let b=peer.encryption().get_device(worker.user_id().unwrap(),worker.device_id().unwrap()).await.unwrap().unwrap().is_verified();
                    if a&&b{break;}
                    tokio::time::sleep(Duration::from_millis(50)).await;
                }
            }).await.expect("Completed SAS must persist verified trust on both devices");
            eprintln!("incoming worker stage: both devices verified");
            commands.send(Command::Logout).await.unwrap();
            loop{match events.recv().await.unwrap(){Event::SignedOut=>break,Event::Error(message)=>panic!("Worker sign-out failed: {message}"),_=>{}}}
            peer_sync.abort();peer.logout().await.unwrap();
            eprintln!("incoming worker stage: signed out");
        }).await.expect("Incoming account-worker verification exceeded its time limit");
    }
}
