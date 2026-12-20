// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
rootProject.name = "simplego-pegasus-check-android"

pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
    }
}
dependencyResolutionManagement {
    repositories { mavenCentral() }
}

include(":quickcheck")

// The collector reads the system APIs of a phone. It is compiled here only against the Android SDK
// stubs (android.jar) to prove that it compiles; it is never installed or run in this repository's CI.
// It is skipped when no SDK is found (ANDROID_HOME, or sdk.dir in local.properties).
val sdkDir: String? = System.getenv("ANDROID_HOME") ?: System.getenv("ANDROID_SDK_ROOT")
    ?: file("local.properties").takeIf { it.exists() }?.readLines()
        ?.firstOrNull { it.startsWith("sdk.dir=") }?.substringAfter("=")?.replace("\\\\", "\\")?.replace("\\:", ":")
if (sdkDir != null && file("$sdkDir/platforms/android-35/android.jar").exists()) {
    include(":collector")
    gradle.extra["androidJar"] = "$sdkDir/platforms/android-35/android.jar"
}
