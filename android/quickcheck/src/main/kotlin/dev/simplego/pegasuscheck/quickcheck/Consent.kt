// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import java.time.Instant

/**
 * Consent first, as on the laptop. The items mirror MVT License 1.1, section 3.0 (procedure, privacy, retention,
 * disposal, informed, free) plus the honest limit of this quick check.
 *
 * Who must agree: the licence's "Data Owner" (1.17) is the person who made legitimate use of the device, who may
 * differ from the "Device Owner" (1.16). For a company phone that is the employee who uses it, not only the company.
 * A confirmation by someone who only owns or manages the phone is refused.
 */
object ConsentItems {
    val ALL = listOf("data_owner", "what_is_read", "privacy", "where_kept", "how_deleted", "limits", "own_free_choice")
    const val VERSION = "2"   // 2: the person who uses the phone must agree; version 1 records are not valid
}

enum class ConfirmedBy { USER, DEVICE_OWNER_ONLY }

class Consent internal constructor(
    val checkId: String,
    val items: Set<String>,
    val version: String,
    val acceptedAt: String,
    val confirmedBy: ConfirmedBy,
) {
    fun isValidFor(id: String) = checkId == id && version == ConsentItems.VERSION && items == ConsentItems.ALL.toSet() && confirmedBy == ConfirmedBy.USER

    companion object {
        /** [confirmedBy] says who confirms; [personPresent]: that person holds the phone and confirms this personally. */
        fun confirm(checkId: String, accepted: Collection<String>, confirmedBy: ConfirmedBy, personPresent: Boolean, now: Instant = Instant.now()): Consent {
            if (confirmedBy != ConfirmedBy.USER) throw ConsentRequired("the person who uses the phone must confirm this personally, not only its owner or employer")
            if (!personPresent) throw ConsentRequired("the person who uses the phone must confirm this personally")
            val missing = ConsentItems.ALL.filter { it !in accepted.toSet() }
            if (missing.isNotEmpty()) throw ConsentRequired("not accepted: " + missing.joinToString(", "))
            return Consent(checkId, ConsentItems.ALL.toSet(), ConsentItems.VERSION, now.toString(), confirmedBy)
        }
    }
}
