package com.example.myapplication.ui.screens

import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView
import com.example.myapplication.data.models.ChatMessage
import com.example.myapplication.data.models.MediaHubCategory
import com.example.myapplication.data.models.MediaHubItem

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CineSportHubScreen() {
    var selectedCategory by remember { mutableStateOf(MediaHubCategory.SPORTS) }

    var sportsItems by remember {
        mutableStateOf(
            listOf(
                MediaHubItem(
                    id = "s1",
                    title = "Chelsea vs Liverpool",
                    subtitle = "Premier League • Stamford Bridge",
                    status = "● 78' Live",
                    viewers = "1,482",
                    videoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                    backupVideoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
                    posterUrl = "",
                    category = MediaHubCategory.SPORTS,
                    isFavorite = true
                ),
                MediaHubItem(
                    id = "s2",
                    title = "Real Madrid vs Barcelona",
                    subtitle = "El Clásico • Bernabéu",
                    status = "● HT Live",
                    viewers = "3,210",
                    videoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
                    backupVideoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                    posterUrl = "",
                    category = MediaHubCategory.SPORTS
                )
            )
        )
    }

    var movieItems by remember {
        mutableStateOf(
            listOf(
                MediaHubItem(
                    id = "m1",
                    title = "Interstellar (2014)",
                    subtitle = "Sci-Fi • Watch Party Sync",
                    status = "🎬 Watch Party",
                    viewers = "840",
                    videoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4",
                    backupVideoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
                    posterUrl = "",
                    category = MediaHubCategory.MOVIES,
                    isFavorite = true,
                    director = "Christopher Nolan",
                    genre = "Sci-Fi, Adventure",
                    runtime = "2h 49m",
                    rating = "⭐ 8.7/10",
                    plot = "Earth's future has been riddled by disaster and famine. A team of explorers travel through a wormhole in space to ensure humanity's survival."
                ),
                MediaHubItem(
                    id = "m2",
                    title = "Blade Runner 2049",
                    subtitle = "Cyberpunk • Watch Party Sync",
                    status = "🎬 Watch Party",
                    viewers = "620",
                    videoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
                    backupVideoUrl = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4",
                    posterUrl = "",
                    category = MediaHubCategory.MOVIES,
                    director = "Denis Villeneuve",
                    genre = "Sci-Fi, Mystery",
                    runtime = "2h 44m",
                    rating = "⭐ 8.0/10",
                    plot = "Young Blade Runner K's discovery of a long-buried secret leads him to track down former Blade Runner Rick Deckard."
                )
            )
        )
    }

    val currentList = if (selectedCategory == MediaHubCategory.SPORTS) sportsItems else movieItems
    var selectedItem by remember(selectedCategory) { mutableStateOf(currentList.first()) }

    var activeTab by remember { mutableIntStateOf(0) }
    var username by remember { mutableStateOf("AlexR") }
    var messageInput by remember { mutableStateOf("") }
    var messages by remember {
        mutableStateOf(
            listOf(
                ChatMessage("Sarah99", "This stream quality is buttery smooth! 🔥"),
                ChatMessage("Kiren", "Who else is hyped for tonight?"),
                ChatMessage("MovieBuff", "That scene right here is iconic.")
            )
        )
    }

    val context = LocalContext.current
    val exoPlayer = remember {
        ExoPlayer.Builder(context).build().apply {
            setMediaItem(MediaItem.fromUri(Uri.parse(selectedItem.videoUrl)))
            prepare()
            playWhenReady = true
        }
    }

    DisposableEffect(selectedItem.videoUrl) {
        exoPlayer.setMediaItem(MediaItem.fromUri(Uri.parse(selectedItem.videoUrl)))
        exoPlayer.prepare()
        exoPlayer.play()
        onDispose {
            // Keep player alive or release if desired
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            exoPlayer.release()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("CINESPORT", fontWeight = FontWeight.Bold, fontSize = 18.sp, color = Color.White)
                        Row(
                            modifier = Modifier
                                .clip(RoundedCornerShape(8.dp))
                                .background(Color(0xFF12151C))
                                .border(1.dp, Color(0xFF222834), RoundedCornerShape(8.dp))
                                .padding(2.dp)
                        ) {
                            Button(
                                onClick = {
                                    selectedCategory = MediaHubCategory.SPORTS
                                    selectedItem = sportsItems.first()
                                },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = if (selectedCategory == MediaHubCategory.SPORTS) Color(0xFF1B202A) else Color.Transparent,
                                    contentColor = if (selectedCategory == MediaHubCategory.SPORTS) Color.White else Color.Gray
                                ),
                                shape = RoundedCornerShape(6.dp),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 4.dp)
                            ) {
                                Text("⚽ Sports", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                            }
                            Button(
                                onClick = {
                                    selectedCategory = MediaHubCategory.MOVIES
                                    selectedItem = movieItems.first()
                                },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = if (selectedCategory == MediaHubCategory.MOVIES) Color(0xFF1B202A) else Color.Transparent,
                                    contentColor = if (selectedCategory == MediaHubCategory.MOVIES) Color.White else Color.Gray
                                ),
                                shape = RoundedCornerShape(6.dp),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 4.dp)
                            ) {
                                Text("🎬 Movies", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                },
                actions = {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(end = 12.dp)
                    ) {
                        Text(username, fontSize = 13.sp, color = Color.LightGray, fontWeight = FontWeight.Medium)
                        Box(
                            modifier = Modifier
                                .size(34.dp)
                                .clip(CircleShape)
                                .background(Brush.linearGradient(listOf(Color(0xFF3B82F6), Color(0xFF1D4ED8)))),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(username.take(2).uppercase(), fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Color.White)
                        }
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = Color(0xFF0F1115))
            )
        },
        containerColor = Color(0xFF090A0F)
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Video Stage Card with ExoPlayer PlayerView
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(16f / 9f),
                shape = RoundedCornerShape(12.dp),
                colors = CardDefaults.cardColors(containerColor = Color.Black)
            ) {
                Box(modifier = Modifier.fillMaxSize()) {
                    AndroidView(
                        factory = { ctx ->
                            PlayerView(ctx).apply {
                                player = exoPlayer
                                useController = true
                            }
                        },
                        modifier = Modifier.fillMaxSize()
                    )
                    // Overlay Badge
                    Surface(
                        color = Color.Black.copy(alpha = 0.7f),
                        shape = RoundedCornerShape(6.dp),
                        modifier = Modifier
                            .align(Alignment.TopStart)
                            .padding(12.dp)
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(8.dp)
                                    .clip(CircleShape)
                                    .background(Color(0xFFEF4444))
                            )
                            Text(selectedItem.status, fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color.White)
                        }
                    }
                }
            }

            // Metadata Card with Favorite Toggle
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF12151C))
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp), modifier = Modifier.weight(1f)) {
                        Text(selectedItem.title, fontSize = 18.sp, fontWeight = FontWeight.Bold, color = Color.White)
                        Text(selectedItem.subtitle, fontSize = 13.sp, color = Color.Gray)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        IconButton(onClick = {
                            val updatedItem = selectedItem.copy(isFavorite = !selectedItem.isFavorite)
                            selectedItem = updatedItem
                            if (selectedCategory == MediaHubCategory.SPORTS) {
                                sportsItems = sportsItems.map { if (it.id == updatedItem.id) updatedItem else it }
                            } else {
                                movieItems = movieItems.map { if (it.id == updatedItem.id) updatedItem else it }
                            }
                        }) {
                            Icon(
                                imageVector = if (selectedItem.isFavorite) Icons.Default.Favorite else Icons.Default.FavoriteBorder,
                                contentDescription = "Favorite",
                                tint = if (selectedItem.isFavorite) Color(0xFFEF4444) else Color.Gray
                            )
                        }
                        Surface(
                            color = Color(0xFF3B82F6).copy(alpha = 0.1f),
                            shape = RoundedCornerShape(16.dp),
                            border = BorderStroke(1.dp, Color(0xFF3B82F6).copy(alpha = 0.3.dp))
                        ) {
                            Text(
                                text = "👀 ${selectedItem.viewers}",
                                color = Color(0xFF3B82F6),
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp)
                            )
                        }
                    }
                }
            }

            // Catalog Switcher Strip
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(
                    text = if (selectedCategory == MediaHubCategory.SPORTS) "SWITCH LIVE MATCH" else "SWITCH MOVIE",
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold,
                    color = Color.Gray
                )
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(currentList) { item ->
                        val isSelected = item.id == selectedItem.id
                        Surface(
                            modifier = Modifier
                                .width(160.dp)
                                .clickable { selectedItem = item },
                            shape = RoundedCornerShape(8.dp),
                            color = if (isSelected) Color(0xFF1B202A) else Color(0xFF12151C),
                            border = BorderStroke(1.dp, if (isSelected) Color(0xFFEF4444) else Color(0xFF222834))
                        ) {
                            Column(modifier = Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(item.title, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Color.White, maxLines = 1)
                                Text(item.status, fontSize = 11.sp, color = Color.Gray)
                            }
                        }
                    }
                }
            }

            // Sidebar / Interactive Panel Card with Watchlist Tab
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
                shape = RoundedCornerShape(12.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF12151C))
            ) {
                Column(modifier = Modifier.fillMaxSize()) {
                    // Tabs
                    TabRow(
                        selectedTabIndex = activeTab,
                        containerColor = Color(0xFF090A0F),
                        contentColor = Color.White
                    ) {
                        val tabs = if (selectedCategory == MediaHubCategory.SPORTS) {
                            listOf("Chat", "Overview", "Stats", "Watchlist")
                        } else {
                            listOf("Chat", "Synopsis", "Cast", "Watchlist")
                        }
                        tabs.forEachIndexed { index, title ->
                            Tab(
                                selected = activeTab == index,
                                onClick = { activeTab = index },
                                text = { Text(title, fontSize = 12.sp, fontWeight = FontWeight.Bold) }
                            )
                        }
                    }

                    // Tab Content
                    Box(modifier = Modifier
                        .fillMaxWidth()
                        .weight(1f)
                        .padding(12.dp)) {
                        when (activeTab) {
                            0 -> {
                                // Chat Tab
                                Column(modifier = Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        Text("Chatting as: $username", fontSize = 12.sp, color = Color(0xFF93C5FD))
                                    }
                                    LazyColumn(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .weight(1f),
                                        verticalArrangement = Arrangement.spacedBy(6.dp)
                                    ) {
                                        items(messages) { msg ->
                                            Surface(
                                                color = if (msg.user == username) Color(0xFF3B82F6).copy(alpha = 0.08f) else Color.White.copy(alpha = 0.02f),
                                                shape = RoundedCornerShape(6.dp),
                                                border = BorderStroke(1.dp, if (msg.user == username) Color(0xFF3B82F6).copy(alpha = 0.2f) else Color.Transparent)
                                            ) {
                                                Text(
                                                    text = "${msg.user}: ${msg.text}",
                                                    fontSize = 13.sp,
                                                    color = Color.White,
                                                    modifier = Modifier.padding(8.dp)
                                                )
                                            }
                                        }
                                    }
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        OutlinedTextField(
                                            value = messageInput,
                                            onValueChange = { messageInput = it },
                                            placeholder = { Text("Write a message...", fontSize = 13.sp) },
                                            modifier = Modifier.weight(1f),
                                            shape = RoundedCornerShape(8.dp),
                                            colors = OutlinedTextFieldDefaults.colors(
                                                focusedBorderColor = Color(0xFF3B82F6),
                                                unfocusedBorderColor = Color(0xFF222834),
                                                focusedTextColor = Color.White,
                                                unfocusedTextColor = Color.White
                                            )
                                        )
                                        Button(
                                            onClick = {
                                                if (messageInput.isNotBlank()) {
                                                    messages = messages + ChatMessage(username, messageInput.trim())
                                                    messageInput = ""
                                                }
                                            },
                                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFEF4444)),
                                            shape = RoundedCornerShape(8.dp)
                                        ) {
                                            Text("Send", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                                        }
                                    }
                                }
                            }
                            1 -> {
                                // Overview or Synopsis Tab
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    if (selectedCategory == MediaHubCategory.SPORTS) {
                                        Text("Match Timeline", fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                        Text("82' - Substitution for Chelsea: R. Sterling replaces C. Palmer.", fontSize = 13.sp, color = Color.Gray)
                                        Text("74' - ⚽ GOAL! Liverpool 2-1 Chelsea (D. Núñez).", fontSize = 13.sp, color = Color.Gray)
                                        Text("61' - Yellow card shown to E. Fernández (Chelsea).", fontSize = 13.sp, color = Color.Gray)
                                        Text("HT  - Half-Time Score: Chelsea 1-1 Liverpool.", fontSize = 13.sp, color = Color.Gray)
                                    } else {
                                        Text(selectedItem.title, fontSize = 15.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                        Spacer(modifier = Modifier.height(4.dp))
                                        Text(selectedItem.plot ?: "", fontSize = 13.sp, color = Color.Gray, lineHeight = 20.sp)
                                        Spacer(modifier = Modifier.height(8.dp))
                                        Text("Director: ${selectedItem.director}", fontSize = 13.sp, color = Color.LightGray)
                                        Text("Genre: ${selectedItem.genre}", fontSize = 13.sp, color = Color.LightGray)
                                        Text("Runtime: ${selectedItem.runtime} | Rating: ${selectedItem.rating}", fontSize = 13.sp, color = Color.LightGray)
                                    }
                                }
                            }
                            2 -> {
                                // Stats or Cast Tab
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    if (selectedCategory == MediaHubCategory.SPORTS) {
                                        Text("Live Match Statistics", fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                        Text("Possession: 52% - 48%", fontSize = 13.sp, color = Color.Gray)
                                        Text("Shots on Target: 7 - 9", fontSize = 13.sp, color = Color.Gray)
                                        Text("Corner Kicks: 3 - 6", fontSize = 13.sp, color = Color.Gray)
                                    } else {
                                        Text("Top Cast", fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                        Text("• Matthew McConaughey (Cooper)", fontSize = 13.sp, color = Color.Gray)
                                        Text("• Anne Hathaway (Brand)", fontSize = 13.sp, color = Color.Gray)
                                        Text("• Jessica Chastain (Murph)", fontSize = 13.sp, color = Color.Gray)
                                    }
                                }
                            }
                            3 -> {
                                // Watchlist Tab (Favorites)
                                val favorites = (sportsItems + movieItems).filter { it.isFavorite }
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text("My Watchlist & Favorites", fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                    if (favorites.isEmpty()) {
                                        Text("No favorites saved yet. Tap the heart icon to bookmark streams!", fontSize = 13.sp, color = Color.Gray)
                                    } else {
                                        LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                            items(favorites) { fav ->
                                                Surface(
                                                    modifier = Modifier
                                                        .fillMaxWidth()
                                                        .clickable { selectedItem = fav },
                                                    shape = RoundedCornerShape(8.dp),
                                                    color = Color(0xFF1B202A),
                                                    border = BorderStroke(1.dp, Color(0xFF222834))
                                                ) {
                                                    Row(
                                                        modifier = Modifier.padding(10.dp),
                                                        horizontalArrangement = Arrangement.SpaceBetween,
                                                        verticalAlignment = Alignment.CenterVertically
                                                    ) {
                                                        Column {
                                                            Text(fav.title, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Color.White)
                                                            Text(fav.subtitle, fontSize = 11.sp, color = Color.Gray)
                                                        }
                                                        Icon(imageVector = Icons.Default.Favorite, contentDescription = "Fav", tint = Color(0xFFEF4444), modifier = Modifier.size(16.dp))
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
