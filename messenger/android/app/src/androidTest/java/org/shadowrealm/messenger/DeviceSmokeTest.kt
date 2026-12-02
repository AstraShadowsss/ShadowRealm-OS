package org.shadowrealm.messenger
import androidx.test.core.app.ActivityScenario
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Test
import org.junit.runner.RunWith
import org.junit.Assert.*
import org.json.JSONObject
import java.io.File
@RunWith(AndroidJUnit4::class)
class DeviceSmokeTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    @Test fun testLaunchAndIdentity() { ActivityScenario.launch(MainActivity::class.java).use { scenario -> scenario.onActivity { a -> assertNotNull(a);assertEquals("Shadow Messenger",a.applicationInfo.loadLabel(a.packageManager).toString());assertFalse(a.applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_ALLOW_BACKUP != 0) } } }
    @Test fun testBuiltInChimesDecode() {
        for(resource in listOf(R.raw.message,R.raw.mention,R.raw.sign_on,R.raw.sign_off)) {
            val player=android.media.MediaPlayer.create(instrumentation.targetContext,resource)
            assertNotNull(player);assertTrue(player.duration in 100..2000);player.release()
        }
    }
    @Test fun testKeystoreRoundTrip() {
        val context=instrumentation.targetContext
        val vault=SecureVault(context)
        check(vault.load()==null) { "Only run smoke tests on a clean test app profile" }
        val secret="fixture-private-token-"+vault.randomSecret()
        vault.save(JSONObject().put("test",secret))
        assertEquals(secret,vault.load()!!.getString("test"))
        val stored=File(context.noBackupFilesDir,"session.enc").readText()
        assertFalse(stored.contains(secret));assertFalse(stored.contains("fixture-private-token"))
        val before=JSONObject(stored).getString("iv")
        vault.save(JSONObject().put("test",secret));assertNotEquals(before,JSONObject(File(context.noBackupFilesDir,"session.enc").readText()).getString("iv"))
        val tampered=JSONObject(File(context.noBackupFilesDir,"session.enc").readText())
        val ciphertext=android.util.Base64.decode(tampered.getString("ciphertext"),android.util.Base64.NO_WRAP);ciphertext[0]=(ciphertext[0].toInt() xor 1).toByte()
        tampered.put("ciphertext",android.util.Base64.encodeToString(ciphertext,android.util.Base64.NO_WRAP));File(context.noBackupFilesDir,"session.enc").writeText(tampered.toString())
        try{vault.load();fail("Tampering must fail authentication")}catch(_:javax.crypto.AEADBadTagException){}
        vault.clear();assertNull(vault.load())
    }
}
