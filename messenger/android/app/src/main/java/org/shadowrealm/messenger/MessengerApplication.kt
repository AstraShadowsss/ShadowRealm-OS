package org.shadowrealm.messenger

import android.app.Application
import org.matrix.rustcomponents.sdk.*

class MessengerApplication: Application() {
    override fun onCreate() {
        super.onCreate()
        org.matrix.rustsdk.Android.init(this)
        val testing = BuildConfig.DEBUG && java.io.File(filesDir, "test-sdk-logging").exists()
        initPlatform(TracingConfiguration(if(testing) LogLevel.DEBUG else LogLevel.ERROR, emptyList(), if(testing) listOf("rustls_platform_verifier","reqwest","hyper","rustls") else emptyList(), testing, null, null), false)
    }
}
