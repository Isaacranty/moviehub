package com.example.myapplication.data.models

enum class MediaHubCategory {
    SPORTS, MOVIES
}

data class MediaHubItem(
    val id: String,
    val title: String,
    val subtitle: String,
    val status: String,
    val viewers: String,
    val videoUrl: String,
    val backupVideoUrl: String,
    val posterUrl: String,
    val category: MediaHubCategory,
    val isFavorite: Boolean = false,
    // Movie specific fields
    val director: String? = null,
    val genre: String? = null,
    val runtime: String? = null,
    val rating: String? = null,
    val plot: String? = null
)

data class ChatMessage(
    val user: String,
    val text: String,
    val timestamp: Long = System.currentTimeMillis()
)
