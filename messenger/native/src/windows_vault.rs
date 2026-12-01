//! Chunked Credential Manager storage for provider sessions exceeding one credential.
use crate::vault::{Vault,SERVICE};
use keyring::{Entry,Error};
use serde::{Deserialize,Serialize};
use zeroize::Zeroizing;
const PREFIX:&str="shadow-messenger-vault-v1:";
const CHUNK_BYTES:usize=1000;
const MAX_BYTES:usize=1024*1024;
#[derive(Serialize,Deserialize)]
struct Manifest { generation:String, chunks:usize, bytes:usize }
impl Vault {
    fn chunk(&self,m:&Manifest,index:usize)->Result<Entry,&'static str>{
        Entry::new(SERVICE,&format!("{}-{}-{index}",self.account,m.generation)).map_err(|_|"The secure session store is unavailable.")
    }
    fn manifest(raw:&str)->Result<Option<Manifest>,&'static str>{
        let Some(json)=raw.strip_prefix(PREFIX) else{return Ok(None)};
        let m:Manifest=serde_json::from_str(json).map_err(|_|"The saved session metadata is invalid.")?;
        if m.generation.len()!=32||!m.generation.bytes().all(|b|b.is_ascii_hexdigit())||m.chunks==0||m.chunks>2048||m.bytes>MAX_BYTES{return Err("The saved session metadata is invalid.")}
        Ok(Some(m))
    }
    fn clean_chunks(&self,m:&Manifest){for i in 0..m.chunks{if let Ok(entry)=self.chunk(m,i){let _=entry.delete_credential();}}}
    pub fn load(&self)->Result<Option<Zeroizing<String>>,&'static str>{
        let raw=match self.entry.get_password(){Ok(s)=>Zeroizing::new(s),Err(Error::NoEntry)=>return Ok(None),Err(_)=>return Err("Unlock the Windows credential store to restore this account.")};
        let Some(m)=Self::manifest(&raw)? else{return Ok(Some(raw))};
        let mut value=Zeroizing::new(String::with_capacity(m.bytes));
        for i in 0..m.chunks{
            let part=Zeroizing::new(self.chunk(&m,i)?.get_password().map_err(|_|"The saved session is incomplete. Sign in again.")?);
            if part.len()>CHUNK_BYTES||value.len()+part.len()>MAX_BYTES{return Err("The saved session metadata is invalid.")}
            value.push_str(&part);
        }
        if value.len()!=m.bytes{return Err("The saved session is incomplete. Sign in again.")}
        Ok(Some(value))
    }
    pub fn save(&self,value:&str)->Result<(),&'static str>{
        if value.is_empty()||value.len()>MAX_BYTES{return Err("The account session is too large to save securely.")}
        let old=match self.entry.get_password(){Ok(s)=>Some(Zeroizing::new(s)),Err(Error::NoEntry)=>None,Err(_)=>return Err("The Windows credential store could not be opened.")};
        let mut random=[0u8;16];getrandom::fill(&mut random).map_err(|_|"Secure randomness is unavailable.")?;
        let mut m=Manifest{generation:random.iter().map(|b|format!("{b:02x}")).collect(),chunks:0,bytes:value.len()};
        let mut offset=0;
        // The pointer is committed last, so a failed update retains the previous session.
        while offset<value.len(){
            let mut end=(offset+CHUNK_BYTES).min(value.len());while !value.is_char_boundary(end){end-=1;}
            let entry=self.chunk(&m,m.chunks)?;m.chunks+=1;
            if entry.set_password(&value[offset..end]).is_err(){self.clean_chunks(&m);return Err("The account was not saved in the Windows credential store.")}
            offset=end;
        }
        let pointer=format!("{PREFIX}{}",serde_json::to_string(&m).map_err(|_|"The session metadata could not be saved.")?);
        if self.entry.set_password(&pointer).is_err(){self.clean_chunks(&m);return Err("The account was not saved in the Windows credential store.")}
        if let Some(old)=old{if let Ok(Some(previous))=Self::manifest(&old){self.clean_chunks(&previous);}}
        Ok(())
    }
    pub fn remove(&self)->Result<(),&'static str>{
        let old=match self.entry.get_password(){Ok(s)=>Some(Zeroizing::new(s)),Err(Error::NoEntry)=>None,Err(_)=>return Err("The saved account could not be read from Windows Credential Manager.")};
        match self.entry.delete_credential(){Ok(())|Err(Error::NoEntry)=>{},Err(_)=>return Err("The saved account could not be removed from Windows Credential Manager.")}
        if let Some(old)=old{if let Ok(Some(m))=Self::manifest(&old){self.clean_chunks(&m);}}
        Ok(())
    }
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn large_unicode_sessions_replace_legacy_credentials(){
        let name=format!("large-session-test-{}",std::process::id());
        let vault=Vault{entry:Entry::new(SERVICE,&name).unwrap(),account:name};
        struct Cleanup(Vault);impl Drop for Cleanup{fn drop(&mut self){let _=self.0.remove();}}
        let guard=Cleanup(vault);let v=&guard.0;
        assert!(v.load().unwrap().is_none());
        v.entry.set_password("legacy session").unwrap();assert_eq!(v.load().unwrap().unwrap().as_str(),"legacy session");
        let value="Session-\u{1f510}-\u{e9}-".repeat(3000);v.save(&value).unwrap();assert_eq!(v.load().unwrap().unwrap().as_str(),value);
        let old=Vault::manifest(&v.entry.get_password().unwrap()).unwrap().unwrap();
        v.save("replacement").unwrap();assert_eq!(v.load().unwrap().unwrap().as_str(),"replacement");
        for index in 0..old.chunks{assert!(matches!(v.chunk(&old,index).unwrap().get_password(),Err(Error::NoEntry)));}
        assert!(v.save(&"x".repeat(MAX_BYTES+1)).is_err());assert_eq!(v.load().unwrap().unwrap().as_str(),"replacement");
        v.remove().unwrap();assert!(v.load().unwrap().is_none());
    }
}
