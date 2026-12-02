import java.security.MessageDigest

plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "org.shadowrealm.messenger"
    compileSdk = 36
    defaultConfig {
        applicationId = "org.shadowrealm.messenger"
        buildConfigField("boolean", "QA_FIXTURE", "false")
        minSdk = 26
        targetSdk = 35
        versionCode = 2
        versionName = "0.1.0-beta1"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    buildFeatures { buildConfig = true }
    buildTypes { release { isMinifyEnabled = false } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    packaging { resources.excludes += setOf("META-INF/AL2.0", "META-INF/LGPL2.1") }
}
dependencies {
    implementation("org.rustls:rustls-platform-verifier:0.2.0")
    implementation("org.matrix.rustcomponents:sdk-android:26.11.17")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation("junit:junit:4.13.2")
}

// A disposable test CA is included only when this private build property is supplied.
val qaCertificate = providers.gradleProperty("qaCertificate").orNull
if (qaCertificate != null) {
    require(gradle.startParameter.taskNames.none { it.contains("release", ignoreCase = true) }) {
        "A QA trust anchor must never be included in a release build."
    }
    android.defaultConfig.buildConfigField("boolean", "QA_FIXTURE", "true")
    val qaResources = layout.buildDirectory.dir("generated/qa-res")
    android.sourceSets.getByName("debug").res.srcDir(qaResources)
    val prepareQaTrust = tasks.register("prepareQaTrust") {
        inputs.file(qaCertificate)
        outputs.dir(qaResources)
        doLast {
            val root = qaResources.get().asFile
            root.deleteRecursively(); root.resolve("raw").mkdirs()
            file(qaCertificate).copyTo(root.resolve("raw/qa_fixture_ca.crt"), overwrite = true)

        }
    }
    tasks.matching { it.name == "preDebugBuild" }.configureEach { dependsOn(prepareQaTrust) }
}


tasks.register("runtimeInventory") {
    val report=layout.buildDirectory.file("reports/runtime-dependencies.tsv")
    outputs.file(report)
    doLast {
        val rows=configurations.getByName("debugRuntimeClasspath").resolvedConfiguration.resolvedArtifacts.map { artifact ->
            val digest=MessageDigest.getInstance("SHA-256")
            artifact.file.inputStream().use { input -> val buffer=ByteArray(65536);while(true){val count=input.read(buffer);if(count<0)break;digest.update(buffer,0,count)} }
            "${artifact.moduleVersion.id}\t${artifact.file.name}\t${digest.digest().joinToString(""){"%02x".format(it)}}"
        }.sorted()
        report.get().asFile.apply {parentFile.mkdirs();writeText("Module\tArtifact\tSHA256\n"+rows.joinToString("\n")+"\n")}
    }
}
