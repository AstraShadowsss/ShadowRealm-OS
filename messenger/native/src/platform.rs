//! User storage and runtime locations for each supported desktop.
use std::{fs,path::{Path,PathBuf}};
fn absolute_env(name:&str)->Option<PathBuf>{std::env::var_os(name).map(PathBuf::from).filter(|p|p.is_absolute())}
#[cfg(not(windows))]
fn xdg(name:&str,fallback:&str)->Option<PathBuf>{absolute_env(name).or_else(||absolute_env("HOME").map(|p|p.join(fallback))).map(|p|p.join("shadow-messenger"))}
#[cfg(windows)]
pub fn data_dir()->Option<PathBuf>{absolute_env("LOCALAPPDATA").map(|p|p.join("Shadow Messenger"))}
#[cfg(not(windows))]
pub fn data_dir()->Option<PathBuf>{xdg("XDG_DATA_HOME",".local/share")}
#[cfg(windows)]
pub fn config_dir()->Option<PathBuf>{data_dir().map(|p|p.join("config"))}
#[cfg(not(windows))]
pub fn config_dir()->Option<PathBuf>{xdg("XDG_CONFIG_HOME",".config")}
#[cfg(windows)]
pub fn cache_dir()->Option<PathBuf>{data_dir().map(|p|p.join("cache"))}
#[cfg(not(windows))]
pub fn cache_dir()->Option<PathBuf>{xdg("XDG_CACHE_HOME",".cache")}
pub fn private_directory(path:&Path,recursive:bool)->Result<(),String>{
    let mut builder=fs::DirBuilder::new();builder.recursive(recursive);
    #[cfg(unix)] {use std::os::unix::fs::DirBuilderExt;builder.mode(0o700);}
    builder.create(path).map_err(|_|"Could not create private account storage.")?;
    let metadata=fs::symlink_metadata(path).map_err(|_|"Account storage is unavailable.")?;
    if !metadata.is_dir()||metadata.file_type().is_symlink(){return Err("Account storage must be a private directory.".into());}
    #[cfg(unix)] {use std::os::unix::fs::PermissionsExt;if metadata.permissions().mode()&0o077!=0{return Err("Account storage must be a private directory.".into());}}
    #[cfg(windows)] {use std::os::windows::fs::MetadataExt;if metadata.file_attributes()&0x400!=0{return Err("Account storage cannot be a redirected directory.".into());}}
    Ok(())
}
#[cfg(windows)]
pub fn bundle_dir()->Option<PathBuf>{std::env::current_exe().ok()?.parent().map(Path::to_path_buf)}
#[cfg(windows)]
pub fn init_runtime(){
    // Establish the Windows taskbar/notification identity before creating windows.
    let app_id:Vec<u16>="org.shadowrealm_os.Messenger".encode_utf16().chain(Some(0)).collect();
    unsafe {windows_sys::Win32::UI::Shell::SetCurrentProcessExplicitAppUserModelID(app_id.as_ptr());}
    // All paths are established before GTK and its worker threads start.
    if let Some(root)=bundle_dir(){
        unsafe { std::env::set_var("GSETTINGS_SCHEMA_DIR",root.join("share/glib-2.0/schemas")); }
        if let Some(cache)=cache_dir(){
            use std::os::windows::process::CommandExt;
            let modules=root.join("lib/gdk-pixbuf-2.0/2.10.0/loaders");
            if fs::create_dir_all(&cache).is_ok(){
                let result=std::process::Command::new(root.join("gdk-pixbuf-query-loaders.exe"))
                    .env("GDK_PIXBUF_MODULEDIR",&modules).creation_flags(0x08000000).output();
                if let Ok(output)=result{if output.status.success(){
                    let file=cache.join("pixbuf-loaders.cache");
                    if fs::write(&file,output.stdout).is_ok(){unsafe {std::env::set_var("GDK_PIXBUF_MODULE_FILE",file);}}
                }}
            }
        }


    }
}
#[cfg(not(windows))]
pub fn init_runtime(){}

#[cfg(windows)]
pub fn configure_icons(){
    if let (Some(root),Some(display))=(bundle_dir(),gtk::gdk::Display::default()){
        gtk::IconTheme::for_display(&display).add_search_path(root.join("share/icons"));
        let style=root.join("share/messenger/window-controls.css");
        if style.is_file(){
            let provider=gtk::CssProvider::new();provider.load_from_path(style);
            gtk::style_context_add_provider_for_display(&display,&provider,gtk::STYLE_PROVIDER_PRIORITY_APPLICATION+2);
        }
    }
}
#[cfg(not(windows))]
pub fn configure_icons(){}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn account_directory_is_created_privately(){
        let mut random=[0u8;8];getrandom::fill(&mut random).unwrap();
        let id=random.iter().map(|x|format!("{x:02x}")).collect::<String>();
        let path=std::env::temp_dir().join(format!("shadow-messenger-storage-{id}"));
        private_directory(&path,false).unwrap();
        assert!(path.is_dir());
        #[cfg(unix)] {use std::os::unix::fs::PermissionsExt;assert_eq!(fs::metadata(&path).unwrap().permissions().mode()&0o077,0);}
        fs::remove_dir(&path).unwrap();
    }
    #[test]
    fn storage_locations_are_absolute(){
        for p in [data_dir(),config_dir(),cache_dir()].into_iter().flatten(){assert!(p.is_absolute());}
    }
}
