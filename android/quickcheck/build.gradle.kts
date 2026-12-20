// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
plugins {
    kotlin("jvm")
}

kotlin { jvmToolchain(17) }

dependencies {
    // org.json is part of Android itself (Apache-2.0). The PC tests use the Apache-2.0 "android-json" copy of that API (not the JSON-licensed org.json:json).
    compileOnly("com.vaadin.external.google:android-json:0.0.20131108.vaadin1")
    testImplementation("com.vaadin.external.google:android-json:0.0.20131108.vaadin1")
    testImplementation(kotlin("test"))
}

tasks.test {
    useJUnitPlatform()
    // the shared data (help texts, UI texts, wording rules) is read from the repository, never copied
    systemProperty("pegasuscheck.shared", rootDir.parentFile.resolve("shared").absolutePath)
    // optional live test over Tor: PEGASUS_CHECK_TOR_SOCKS=127.0.0.1:9050
    environment("PEGASUS_CHECK_TOR_SOCKS", System.getenv("PEGASUS_CHECK_TOR_SOCKS") ?: "")
    testLogging { events("passed", "failed", "skipped"); showStandardStreams = false }
}

// On Android the same files are packaged as assets straight from the shared folder:
//   android { sourceSets["main"].assets.srcDir("../../shared") }
