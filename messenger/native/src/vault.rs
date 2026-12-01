//! Persistent credentials use the operating system secure store; no plaintext fallback.
use keyring::Entry;
#[cfg(any(not(windows),test))]
use keyring::Error;
#[cfg(not(windows))]
use zeroize::Zeroizing;
#[cfg(windows)]
#[path="windows_vault.rs"]
mod windows_sessions;

const SERVICE: &str = "org.shadowrealm_os.Messenger";

pub struct Vault { entry: Entry, #[cfg(windows)] account:String }
impl Vault {
    pub fn primary_account() -> Result<Self, &'static str> {
        let account="primary-account".to_owned();
        #[cfg(test)]
        let account=if std::env::var("SHADOW_MESSENGER_ISOLATED_KEYRING_TEST").as_deref()==Ok("1"){
            format!("test-{}",std::env::var("SHADOW_MESSENGER_TEST_NAMESPACE").unwrap_or_else(|_|std::process::id().to_string()))
        }else{account};
        Entry::new(SERVICE, &account)
            .map(|entry| Self { entry, #[cfg(windows)] account })
            .map_err(|_| "The desktop keyring could not be opened.")
    }
    #[cfg(not(windows))]
    pub fn load(&self) -> Result<Option<Zeroizing<String>>, &'static str> {
        match self.entry.get_password() {
            Ok(value) => Ok(Some(Zeroizing::new(value))),
            Err(Error::NoEntry) => Ok(None),
            Err(_) => Err("Unlock the desktop keyring to restore this account."),
        }
    }
    #[cfg(not(windows))]
    pub fn save(&self, serialized_session: &str) -> Result<(), &'static str> {
        self.entry.set_password(serialized_session)
            .map_err(|_| "The account was not saved. Unlock the desktop keyring and try again.")
    }
    #[cfg(not(windows))]
    pub fn remove(&self) -> Result<(), &'static str> {
        match self.entry.delete_credential() {
            Ok(()) | Err(Error::NoEntry) => Ok(()),
            Err(_) => Err("The saved account could not be removed from the desktop keyring."),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires a separate disposable Secret Service session"]
    fn secret_service_round_trip(){
        assert_eq!(std::env::var("SHADOW_MESSENGER_ISOLATED_KEYRING_TEST").as_deref(),Ok("1"));
        let vault=Vault::primary_account().unwrap();
        assert!(vault.load().unwrap().is_none());
        vault.save("non-sensitive test session payload").unwrap();
        assert_eq!(vault.load().unwrap().unwrap().as_str(),"non-sensitive test session payload");
        vault.remove().unwrap();assert!(vault.load().unwrap().is_none());
    }
}

#[cfg(all(test,windows))]
mod windows_tests{
    use super::*;
    #[test]
    #[ignore = "removes only an explicitly isolated acceptance-test credential"]
    fn cleanup_isolated_account(){
        assert_eq!(std::env::var("SHADOW_MESSENGER_ISOLATED_KEYRING_TEST").as_deref(),Ok("1"));
        let namespace=std::env::var("SHADOW_MESSENGER_TEST_NAMESPACE").unwrap();
        assert!(namespace.starts_with("acceptance-")&&namespace.len()<=80&&namespace.chars().all(|c|c.is_ascii_alphanumeric()||c=='-'));
        let vault=Vault::primary_account().unwrap();vault.remove().unwrap();assert!(vault.load().unwrap().is_none());
    }
    #[test]
    fn windows_credential_store_round_trip(){
        let name=format!("windows-port-test-{}",std::process::id());
        let entry=Entry::new("org.shadowrealm_os.Messenger.Tests",&name).unwrap();
        struct Cleanup(Entry);
        impl Drop for Cleanup{fn drop(&mut self){let _=self.0.delete_credential();}}
        let cleanup=Cleanup(entry);
        assert!(matches!(cleanup.0.get_password(),Err(Error::NoEntry)));
        cleanup.0.set_password("non-sensitive Windows storage probe").unwrap();
        assert_eq!(cleanup.0.get_password().unwrap(),"non-sensitive Windows storage probe");
        cleanup.0.delete_credential().unwrap();
        assert!(matches!(cleanup.0.get_password(),Err(Error::NoEntry)));
    }
}
