fn main(){
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref()!=Ok("windows"){return;}
    println!("cargo:rerun-if-changed=../windows/shadow-messenger.ico");
    println!("cargo:rerun-if-changed=../windows/app.manifest");
    let out=std::path::PathBuf::from(std::env::var_os("OUT_DIR").unwrap());
    let rc=out.join("messenger.rc");let object=out.join("messenger-resource.o");
    let root=std::path::PathBuf::from(std::env::var_os("CARGO_MANIFEST_DIR").unwrap()).parent().unwrap().join("windows");
    let quote=|name:&str|root.join(name).to_str().unwrap().replace('\\',"/");
    std::fs::write(&rc,format!("1 ICON \"{}\"\n1 24 \"{}\"\n",quote("shadow-messenger.ico"),quote("app.manifest"))).unwrap();
    assert!(std::process::Command::new(std::env::var_os("WINDRES").unwrap_or_else(||"windres".into())).arg("-i").arg(&rc).arg("-o").arg(&object).status().unwrap().success());
    println!("cargo:rustc-link-arg={}",object.display());
}
