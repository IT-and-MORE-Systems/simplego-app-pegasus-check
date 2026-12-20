// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasus.quickcheck

import java.time.Instant

/**
 * Consent first, as on the laptop. The items mirror MVT License 1.1, section 3.0 (procedure, privacy, retention,
 * disposal, informed, free) plus the honest limit of this quick check.
 */
object ConsentItems {
    val ALL = listOf("what_is_read", "privacy", "where_kept", "how_deleted", "limits", "own_free_choice")
    const val VERSION = "1"
}

class Consent internal constructor(
    val checkId: String,
    val items: Set<String>,
    val version: String,
    val acceptedAt: String,
) {
    fun isValidFor(id: String) = checkId == id && version == ConsentItems.VERSION && items == ConsentItems.ALL.toSet()

    companion object {
        /** [ownerPresent]: the owner of the phone is holding it and confirms this personally. */
        fun confirm(checkId: String, accepted: Collection<String>, ownerPresent: Boolean, now: Instant = Instant.now()): Consent {
            if (!ownerPresent) throw ConsentRequired("the owner of the phone must confirm this personally")
            val missing = ConsentItems.ALL.filter { it !in accepted.toSet() }
            if (missing.isNotEmpty()) throw ConsentRequired("not accepted: " + missing.joinToString(", "))
            return Consent(checkId, ConsentItems.ALL.toSet(), ConsentItems.VERSION, now.toString())
        }
    }
}
