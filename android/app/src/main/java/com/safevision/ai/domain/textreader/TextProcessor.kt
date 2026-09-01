package com.safevision.ai.domain.textreader

import kotlin.math.abs

enum class ReadingMode {
    FULL_TEXT,
    NUMBERS_ONLY
}

enum class NumberCategory {
    PRICE,
    PHONE_NUMBER,
    DECIMAL,
    ROOM_NUMBER,
    PLAIN_NUMBER,
    DATE
}

data class TextBoundingBox(
    val left: Float = 0f,
    val top: Float = 0f,
    val right: Float = 1f,
    val bottom: Float = 1f
)

data class TextBlockItem(
    val text: String,
    val boundingBox: TextBoundingBox = TextBoundingBox(),
    val confidence: Float = 1.0f
)

data class ExtractedNumberItem(
    val raw: String,
    val normalized: String,
    val category: NumberCategory,
    val spokenText: String,
    val boundingBox: TextBoundingBox? = null
)

data class TextReadingResult(
    val fullText: String = "",
    val blocks: List<TextBlockItem> = emptyList(),
    val numbers: List<ExtractedNumberItem> = emptyList(),
    val readingMode: ReadingMode = ReadingMode.FULL_TEXT,
    val formattedSpeech: String = "",
    val timestamp: Long = System.currentTimeMillis()
)

object TextProcessor {

    private val DEVANAGARI_DIGIT_MAP = mapOf(
        '०' to '0', '१' to '1', '२' to '2', '३' to '3', '४' to '4',
        '५' to '5', '६' to '6', '७' to '7', '८' to '8', '९' to '9'
    )

    /**
     * Converts Devanagari digits (०-९) into standard ASCII digits (0-9).
     */
    fun normalizeDevanagariDigits(input: String): String {
        val sb = StringBuilder(input.length)
        for (ch in input) {
            val mapped = DEVANAGARI_DIGIT_MAP[ch]
            if (mapped != null) {
                sb.append(mapped)
            } else {
                sb.append(ch)
            }
        }
        return sb.toString()
    }

    /**
     * Sorts OCR text blocks spatially in natural reading order:
     * Top-to-bottom, grouped into lines (with vertical tolerance), and Left-to-right within each line.
     */
    fun sortBlocksInReadingOrder(blocks: List<TextBlockItem>): List<TextBlockItem> {
        if (blocks.size <= 1) return blocks

        // Group blocks into reading lines using a vertical proximity threshold (approx 4% of frame height)
        val lineTolerance = 0.04f

        val sortedByTop = blocks.sortedBy { it.boundingBox.top }
        val lines = mutableListOf<MutableList<TextBlockItem>>()

        for (block in sortedByTop) {
            var addedToLine = false
            for (line in lines) {
                val lineAvgTop = line.map { it.boundingBox.top }.average().toFloat()
                if (abs(block.boundingBox.top - lineAvgTop) < lineTolerance) {
                    line.add(block)
                    addedToLine = true
                    break
                }
            }
            if (!addedToLine) {
                lines.add(mutableListOf(block))
            }
        }

        // Sort each line left-to-right and flatten
        val result = mutableListOf<TextBlockItem>()
        for (line in lines) {
            line.sortBy { it.boundingBox.left }
            result.addAll(line)
        }
        return result
    }

    /**
     * Cleans and formats the full text extracted from sorted OCR blocks.
     */
    fun cleanAndFormatFullText(blocks: List<TextBlockItem>): String {
        if (blocks.isEmpty()) return ""

        val sorted = sortBlocksInReadingOrder(blocks)
        val seenTexts = mutableSetOf<String>()
        val cleanedLines = mutableListOf<String>()

        for (block in sorted) {
            val text = block.text.trim().replace("\\s+".toRegex(), " ")
            val normalized = normalizeDevanagariDigits(text)
            if (normalized.isNotBlank() && seenTexts.add(normalized.lowercase())) {
                cleanedLines.add(normalized)
            }
        }

        return cleanedLines.joinToString(". ")
    }

    /**
     * Extracts and categorizes numbers from text (prices, phone numbers, decimals, room numbers, etc.)
     * and formats them for natural, unambiguous speech synthesis.
     */
    fun extractNumbers(rawText: String, blocks: List<TextBlockItem> = emptyList()): List<ExtractedNumberItem> {
        val normalized = normalizeDevanagariDigits(rawText)
        val results = mutableListOf<ExtractedNumberItem>()

        // 1. Match Indian Currency Prices (e.g. ₹500, Rs. 250, 50/-, 500 rupees, ५०० रुपये)
        val priceRegex = "(?:(?:₹|RS\\.?|INR)\\s*([0-9]+(?:\\.[0-9]{1,2})?)|([0-9]+(?:\\.[0-9]{1,2})?)\\s*(?:/-|RUPEES?|RUPEE|रुपये|रुपया))".toRegex(RegexOption.IGNORE_CASE)
        val priceMatches = priceRegex.findAll(normalized)
        for (match in priceMatches) {
            val numStr = match.groupValues[1].ifBlank { match.groupValues[2] }
            if (numStr.isNotBlank()) {
                val spoken = "$numStr rupees"
                results.add(
                    ExtractedNumberItem(
                        raw = match.value,
                        normalized = numStr,
                        category = NumberCategory.PRICE,
                        spokenText = spoken
                    )
                )
            }
        }

        // 2. Match 10-digit Indian Mobile / Phone Numbers
        val phoneRegex = "(?:\\+91[\\-\\s]*)?([6-9][0-9]{9})".toRegex()
        val phoneMatches = phoneRegex.findAll(normalized.replace("[\\-\\s]".toRegex(), ""))
        for (match in phoneMatches) {
            val phone = match.groupValues[1]
            val digitsSpoken = phone.toCharArray().joinToString(" ")
            results.add(
                ExtractedNumberItem(
                    raw = match.value,
                    normalized = phone,
                    category = NumberCategory.PHONE_NUMBER,
                    spokenText = "Phone number: $digitsSpoken"
                )
            )
        }

        // 3. Match Decimal Numbers (e.g. 12.50, 99.9)
        val decimalRegex = "([0-9]+\\.[0-9]+)".toRegex()
        val decimalMatches = decimalRegex.findAll(normalized)
        for (match in decimalMatches) {
            val dec = match.groupValues[1]
            if (results.none { it.normalized.contains(dec) }) {
                val parts = dec.split(".")
                val spoken = if (parts.size == 2) "${parts[0]} point ${parts[1]}" else dec
                results.add(
                    ExtractedNumberItem(
                        raw = dec,
                        normalized = dec,
                        category = NumberCategory.DECIMAL,
                        spokenText = spoken
                    )
                )
            }
        }

        // 4. Match Room / Door / Flat / Gate / Bus / Platform / Counter Numbers
        val transitRegex = "(ROOM|FLAT|DOOR|GATE|CABIN|BED|SEAT|DESK|BUS|ROUTE|PLATFORM|COUNTER|TOKEN|SHOP)\\s*([0-9]+[A-Z]?)".toRegex(RegexOption.IGNORE_CASE)
        val transitMatches = transitRegex.findAll(normalized)
        for (match in transitMatches) {
            val prefix = match.groupValues[1].uppercase()
            val num = match.groupValues[2]
            results.add(
                ExtractedNumberItem(
                    raw = match.value,
                    normalized = "$prefix $num",
                    category = NumberCategory.ROOM_NUMBER,
                    spokenText = "$prefix $num"
                )
            )
        }

        // 5. Match Dates (e.g. 29/08/2026, 29-08-2026, 2026/08/29)
        val dateRegex = "\\b([0-9]{1,2}[\\/\\-\\.][0-9]{1,2}[\\/\\-\\.][0-9]{2,4})\\b".toRegex()
        val dateMatches = dateRegex.findAll(normalized)
        for (match in dateMatches) {
            val dateStr = match.groupValues[1]
            if (results.none { it.normalized.contains(dateStr) }) {
                results.add(
                    ExtractedNumberItem(
                        raw = dateStr,
                        normalized = dateStr,
                        category = NumberCategory.DATE,
                        spokenText = "Date $dateStr"
                    )
                )
            }
        }

        // 6. Match General Numbers (Serial Numbers, Standalone Quantities)
        val generalNumRegex = "\\b([0-9]{1,8})\\b".toRegex()
        val genMatches = generalNumRegex.findAll(normalized)
        for (match in genMatches) {
            val num = match.groupValues[1]
            // Skip if already captured in price, phone, room or date
            if (results.none { it.normalized.contains(num) }) {
                val spoken = if (num.length >= 5) {
                    // For long serials/IDs speak digit-by-digit
                    "Number " + num.toCharArray().joinToString(" ")
                } else {
                    num
                }
                results.add(
                    ExtractedNumberItem(
                        raw = num,
                        normalized = num,
                        category = NumberCategory.PLAIN_NUMBER,
                        spokenText = spoken
                    )
                )
            }
        }

        return results
    }

    /**
     * Builds the complete spoken string for a text reading result based on the chosen mode.
     */
    fun buildSpokenOutput(result: TextReadingResult): String {
        return when (result.readingMode) {
            ReadingMode.FULL_TEXT -> {
                if (result.fullText.isNotBlank()) {
                    result.fullText
                } else {
                    "No text detected. Point camera at printed text or a sign."
                }
            }
            ReadingMode.NUMBERS_ONLY -> {
                if (result.numbers.isNotEmpty()) {
                    result.numbers.joinToString(". ") { it.spokenText }
                } else {
                    "No numbers detected. Point camera at prices, labels, or numbers."
                }
            }
        }
    }
}
