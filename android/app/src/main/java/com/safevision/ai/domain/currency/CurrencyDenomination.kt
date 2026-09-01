package com.safevision.ai.domain.currency

import com.safevision.ai.data.model.AppLanguage

enum class CurrencyType {
    NOTE,
    COIN,
    UNKNOWN
}

enum class CurrencyDenomination(
    val value: Int,
    val type: CurrencyType,
    val displayName: String,
    val shortLabel: String,
    val hindiName: String,
    val marathiName: String,
    val colorDescription: String
) {
    // ─── Indian Rupee Coins ──────────────────────────────────────────────────
    INR_1_COIN(
        value = 1,
        type = CurrencyType.COIN,
        displayName = "One Rupee Coin",
        shortLabel = "₹1 COIN",
        hindiName = "एक रुपये का सिक्का",
        marathiName = "एक रुपयाचे नाणे",
        colorDescription = "Stainless Steel / Ferritic"
    ),
    INR_2_COIN(
        value = 2,
        type = CurrencyType.COIN,
        displayName = "Two Rupees Coin",
        shortLabel = "₹2 COIN",
        hindiName = "दो रुपये का सिक्का",
        marathiName = "दोन रुपयांचे नाणे",
        colorDescription = "Stainless Steel / Nickel"
    ),
    INR_5_COIN(
        value = 5,
        type = CurrencyType.COIN,
        displayName = "Five Rupees Coin",
        shortLabel = "₹5 COIN",
        hindiName = "पाँच रुपये का सिक्का",
        marathiName = "पाच रुपयांचे नाणे",
        colorDescription = "Nickel-Brass / Golden"
    ),
    INR_10_COIN(
        value = 10,
        type = CurrencyType.COIN,
        displayName = "Ten Rupees Coin",
        shortLabel = "₹10 COIN",
        hindiName = "दस रुपये का सिक्का",
        marathiName = "दहा रुपयांचे नाणे",
        colorDescription = "Bi-Metallic (Bronze-Aluminium Core, Cupro-Nickel Ring)"
    ),
    INR_20_COIN(
        value = 20,
        type = CurrencyType.COIN,
        displayName = "Twenty Rupees Coin",
        shortLabel = "₹20 COIN",
        hindiName = "बीस रुपये का सिक्का",
        marathiName = "वीस रुपयांचे नाणे",
        colorDescription = "Bi-Metallic 12-Sided (Nickel-Brass Core, Nickel-Silver Ring)"
    ),

    // ─── Indian Rupee Notes (RBI Mahatma Gandhi New Series) ───────────────────
    INR_10_NOTE(
        value = 10,
        type = CurrencyType.NOTE,
        displayName = "Ten Rupees Note",
        shortLabel = "₹10 NOTE",
        hindiName = "दस रुपये का नोट",
        marathiName = "दहा रुपयांची नोट",
        colorDescription = "Chocolate Brown"
    ),
    INR_20_NOTE(
        value = 20,
        type = CurrencyType.NOTE,
        displayName = "Twenty Rupees Note",
        shortLabel = "₹20 NOTE",
        hindiName = "बीस रुपये का नोट",
        marathiName = "वीस रुपयांची नोट",
        colorDescription = "Greenish Yellow"
    ),
    INR_50_NOTE(
        value = 50,
        type = CurrencyType.NOTE,
        displayName = "Fifty Rupees Note",
        shortLabel = "₹50 NOTE",
        hindiName = "पचास रुपये का नोट",
        marathiName = "पन्नास रुपयांची नोट",
        colorDescription = "Fluorescent Blue"
    ),
    INR_100_NOTE(
        value = 100,
        type = CurrencyType.NOTE,
        displayName = "One Hundred Rupees Note",
        shortLabel = "₹100 NOTE",
        hindiName = "एक सौ रुपये का नोट",
        marathiName = "शंभर रुपयांची नोट",
        colorDescription = "Lavender"
    ),
    INR_200_NOTE(
        value = 200,
        type = CurrencyType.NOTE,
        displayName = "Two Hundred Rupees Note",
        shortLabel = "₹200 NOTE",
        hindiName = "दो सौ रुपये का नोट",
        marathiName = "दोनशे रुपयांची नोट",
        colorDescription = "Bright Orange-Yellow"
    ),
    INR_500_NOTE(
        value = 500,
        type = CurrencyType.NOTE,
        displayName = "Five Hundred Rupees Note",
        shortLabel = "₹500 NOTE",
        hindiName = "पाँच सौ रुपये का नोट",
        marathiName = "पाचशे रुपयांची नोट",
        colorDescription = "Stone Grey"
    ),

    // ─── Unknown / Ambiguous ──────────────────────────────────────────────────
    UNKNOWN(
        value = 0,
        type = CurrencyType.UNKNOWN,
        displayName = "Unknown Currency",
        shortLabel = "UNKNOWN",
        hindiName = "अज्ञात मुद्रा",
        marathiName = "अज्ञात चलन",
        colorDescription = "Unrecognized"
    );

    fun isNote(): Boolean = type == CurrencyType.NOTE
    fun isCoin(): Boolean = type == CurrencyType.COIN
    fun isRecognized(): Boolean = this != UNKNOWN

    fun getSpokenAnnouncement(language: AppLanguage): String {
        return when (language) {
            AppLanguage.ENGLISH -> "Indian currency. $displayName."
            AppLanguage.HINDI -> "भारतीय मुद्रा। $hindiName।"
            AppLanguage.MARATHI -> "भारतीय चलन. $marathiName."
        }
    }
}
