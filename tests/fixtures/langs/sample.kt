package com.demo

import com.demo.util.join
import com.demo.model.*

// fun hidden() {}
private const val RAW = """
fun fake() { ${'$'}
"""

@JvmInline
value class Id(val raw: Int)

data class Box<T>(
    val items: List<T> = emptyList(),
) : Base(), Runnable {
    companion object {
        fun <T> of(vararg items: T): Box<T> = Box(items.toList())
    }

    constructor(single: T) : this(listOf(single))

    val size: Int get() = items.size

    override fun run() {
        items.forEach { println("}${it}{ ${"nested { "}") }
        fun local() = 1
    }

    @Suppress("unused")
    suspend fun `load all`(block: (T) -> Unit): List<T> {
        return items
    }
}

sealed interface Shape {
    fun area(): Double
}

enum class Color(val code: String) {
    RED("r"), GREEN("g");

    fun label() = code.uppercase()
}

fun String.shout(times: Int = 1): String =
    uppercase()
        .repeat(times)

fun main() {
    Box.of(1).run()
}

open class Bytes
internal constructor(
    val data: ByteArray,
) : Comparable<Bytes> {
    fun size() = data.size
}

class Screen {
    private val watcher = object : Watcher {
        override fun onChange(text: String) {}
    }

    fun bind() {
        view.post(object : Runnable {
            override fun run() {
                inline fun twice() = 2
            }
        })
    }
}
