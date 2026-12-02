package org.shadowrealm.messenger
import org.junit.Assert.*
import org.junit.Test
class RulesTest {
    @Test fun httpsHomeserver() { assertEquals("https://example.org",Rules.homeserver(" https://example.org/ ")) }
    @Test fun rejectsUnsafeHomeservers() { for (value in listOf("http://example.org","https://user:pass@example.org","https://example.org?token=x","https://example.org#fragment","https:///")) { try { Rules.homeserver(value);fail(value) } catch (_:Exception) {} } }
    @Test fun safeAttachmentNames() { assertEquals("secret.txt",MessengerEngine.safeFilename("../../secret.txt"));assertEquals("attachment",MessengerEngine.safeFilename(".."));assertFalse(MessengerEngine.safeFilename("test\n.txt").contains("\n")) }
    @Test fun messageValidation() { assertEquals(" Hello ",Rules.message(" Hello "));try{Rules.message("   ");fail()}catch(_:IllegalArgumentException){};try{Rules.message("é".repeat(16001));fail()}catch(_:IllegalArgumentException){} }
}
