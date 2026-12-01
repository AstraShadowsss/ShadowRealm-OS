//! Original short notification tones. Playback is best-effort: a missing
//! audio server or file must never interrupt messaging.
use std::{cell::RefCell,fs,path::{Path,PathBuf}};
use gtk::prelude::*;
#[cfg(not(windows))] use std::process::{Command,Stdio};

thread_local! {
    static PLAYERS:RefCell<Vec<gtk::MediaFile>>=const{RefCell::new(Vec::new())};
}

const MESSAGE:&[u8]=include_bytes!("../assets/message.wav");
const MENTION:&[u8]=include_bytes!("../assets/mention.wav");
const SIGN_ON:&[u8]=include_bytes!("../assets/sign-on.wav");
const SIGN_OFF:&[u8]=include_bytes!("../assets/sign-off.wav");

fn bytes(name:&str)->Option<&'static [u8]>{
    match name{"message"=>Some(MESSAGE),"mention"=>Some(MENTION),"sign-on"=>Some(SIGN_ON),"sign-off"=>Some(SIGN_OFF),_=>None}
}
fn cache_path(name:&str)->Option<PathBuf>{
    Some(crate::platform::cache_dir()?.join("sounds").join(format!("{name}.wav")))
}
fn prepare(name:&str)->Option<PathBuf>{
    let data=bytes(name)?;let path=cache_path(name)?;
    if fs::read(&path).ok().as_deref()==Some(data){return Some(path);}
    let directory=path.parent()?;
    fs::create_dir_all(directory).ok()?;
    let temporary=directory.join(format!("{name}.wav.new"));
    fs::write(&temporary,data).ok()?;
    fs::rename(temporary,&path).ok()?;
    Some(path)
}
fn custom(name:&str)->Option<PathBuf>{
    let path=PathBuf::from(crate::settings::get_string(&format!("sound_{name}"))?);
    (path.is_file()&&path.metadata().ok()?.len()>0).then_some(path)
}
fn fallback_media(path:&Path){
    let media=gtk::MediaFile::for_filename(path);
    media.set_volume(0.55);
    media.play();
    PLAYERS.with(|players|{
        let mut players=players.borrow_mut();
        players.retain(|media|media.is_playing());
        players.push(media);
    });
}
#[cfg(not(windows))]
fn play_external_with(path:&Path,players:&[(&str,Vec<String>)])->bool{
    for (program,args) in players{
        if !Path::new(program).is_file(){continue;}
        let result=Command::new(program).args(args).arg(path)
            .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).status();
        if result.is_ok_and(|status|status.success()){return true;}
    }
    false
}
#[cfg(not(windows))]
fn play_external(path:&Path)->bool{
    let volume=((0.90*65536.0) as u32).to_string();
    play_external_with(path,&[
        ("/usr/bin/paplay",vec![format!("--volume={volume}")]),
        ("/usr/bin/pw-play",vec!["--volume=0.55".to_owned()]),
    ])
}

#[cfg(windows)]
fn play_external(path:&Path)->bool{
    use std::os::windows::ffi::OsStrExt;
    use windows_sys::Win32::Media::Audio::{PlaySoundW,SND_FILENAME,SND_SYNC,SND_NODEFAULT};
    let wide:Vec<u16>=path.as_os_str().encode_wide().chain(Some(0)).collect();
    unsafe { PlaySoundW(wide.as_ptr(),std::ptr::null_mut(),SND_FILENAME|SND_SYNC|SND_NODEFAULT)!=0 }
}

#[cfg(all(test,unix))]
mod tests{
    use super::*;

    #[test]
    fn failed_player_falls_through_to_next_player(){
        assert!(play_external_with(Path::new("unused.wav"),&[
            ("/bin/false",vec![]),("/bin/true",vec![]),
        ]));
    }

    #[test]
    fn no_usable_player_reports_failure(){
        assert!(!play_external_with(Path::new("unused.wav"),&[
            ("/nonexistent-shadow-messenger-player",vec![]),("/bin/false",vec![]),
        ]));
    }
}

/// Plays one named event, preferring a user-selected file over the bundled
/// chime. Unknown names are ignored.
pub fn play(name:&str){
    let Some(bundled)=prepare(name) else{return};
    let selected=custom(name);
    std::thread::spawn(move||{
        if let Some(path)=selected{
            if play_external(&path){return;}
        }
        if play_external(&bundled){return;}
        gtk::glib::idle_add_once(move||fallback_media(&bundled));
    });
}
