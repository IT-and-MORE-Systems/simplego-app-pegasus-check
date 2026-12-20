// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
plugins {
    kotlin("jvm")
}

kotlin { jvmToolchain(17) }

dependencies {
    implementation(project(":quickcheck"))
    compileOnly(files(gradle.extra["androidJar"] as String))   // SDK stubs only
}
