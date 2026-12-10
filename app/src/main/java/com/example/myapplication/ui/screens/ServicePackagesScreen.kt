package com.example.myapplication.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Speed
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.myapplication.data.models.ServicePackage

@Composable
fun ServicePackagesScreen(
    currentPackageId: Int,
    availablePackages: List<ServicePackage>,
    onUpgradePackage: (Int) -> Unit
) {
    var selectedPackageToUpgrade by remember { mutableStateOf<ServicePackage?>(null) }
    var showSuccessSnackbar by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(16.dp)
    ) {
        Text(
            text = "Internet Broadband Plans",
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.onSurface
        )
        Text(
            text = "Choose the speed tier that fits your streaming and gaming needs.",
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.padding(bottom = 16.dp)
        )

        LazyColumn(
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            items(availablePackages) { pkg ->
                val isCurrent = pkg.id == currentPackageId

                PackageCard(
                    pkg = pkg,
                    isCurrentPlan = isCurrent,
                    onSelect = {
                        if (!isCurrent) {
                            selectedPackageToUpgrade = pkg
                        }
                    }
                )
            }
        }
    }

    // Confirmation Dialog
    selectedPackageToUpgrade?.let { pkg ->
        AlertDialog(
            onDismissRequest = { selectedPackageToUpgrade = null },
            icon = { Icon(Icons.Default.Speed, contentDescription = "Upgrade") },
            title = { Text("Confirm Plan Change") },
            text = {
                Text(
                    "Are you sure you want to switch your subscription to ${pkg.name} (${pkg.downloadSpeedMbps} Mbps) for $${pkg.price}/month?"
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        onUpgradePackage(pkg.id)
                        selectedPackageToUpgrade = null
                        showSuccessSnackbar = true
                    }
                ) {
                    Text("Confirm Upgrade")
                }
            },
            dismissButton = {
                OutlinedButton(onClick = { selectedPackageToUpgrade = null }) {
                    Text("Cancel")
                }
            }
        )
    }
}

@Composable
fun PackageCard(
    pkg: ServicePackage,
    isCurrentPlan: Boolean,
    onSelect: () -> Unit
) {
    val borderColor = if (isCurrentPlan) MaterialTheme.colorScheme.primary else Color.Transparent
    val borderWidth = if (isCurrentPlan) 2.dp else 0.dp

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .border(borderWidth, borderColor, RoundedCornerShape(20.dp)),
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (pkg.isPopular) MaterialTheme.colorScheme.surfaceVariant else MaterialTheme.colorScheme.surface
        ),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
    ) {
        Column(
            modifier = Modifier.padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(
                        text = pkg.name,
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold
                    )
                    if (pkg.isPopular) {
                        Surface(
                            color = MaterialTheme.colorScheme.tertiaryContainer,
                            shape = RoundedCornerShape(50)
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Star,
                                    contentDescription = "Popular",
                                    tint = MaterialTheme.colorScheme.onTertiaryContainer,
                                    modifier = Modifier.size(12.dp)
                                )
                                Spacer(modifier = Modifier.width(4.dp))
                                Text(
                                    text = "MOST POPULAR",
                                    fontSize = 10.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = MaterialTheme.colorScheme.onTertiaryContainer
                                )
                            }
                        }
                    }
                }

                if (isCurrentPlan) {
                    Surface(
                        color = MaterialTheme.colorScheme.primary,
                        shape = RoundedCornerShape(50)
                    ) {
                        Text(
                            text = "CURRENT PLAN",
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.onPrimary
                        )
                    }
                }
            }

            // Price & Speeds
            Row(
                verticalAlignment = Alignment.Bottom,
                horizontalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(
                    text = "$${pkg.price}",
                    fontSize = 32.sp,
                    fontWeight = FontWeight.ExtraBold,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    text = "/ month",
                    fontSize = 14.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(bottom = 6.dp)
                )
            }

            Text(
                text = pkg.description,
                fontSize = 13.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

            // Features Bullet List
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                FeatureRow("Download Speed: ${pkg.downloadSpeedMbps} Mbps")
                FeatureRow("Upload Speed: ${pkg.uploadSpeedMbps} Mbps")
                FeatureRow("Unlimited Data Consumption (No Cap)")
                FeatureRow("24/7 Priority ISP Support")
            }

            Spacer(modifier = Modifier.height(4.dp))

            Button(
                onClick = onSelect,
                enabled = !isCurrentPlan,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (isCurrentPlan) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.primary
                )
            ) {
                Text(if (isCurrentPlan) "Active Plan" else "Select & Upgrade Plan")
            }
        }
    }
}

@Composable
fun FeatureRow(text: String) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Icon(
            imageVector = Icons.Default.Check,
            contentDescription = "Check",
            tint = MaterialTheme.colorScheme.primary,
            modifier = Modifier.size(16.dp)
        )
        Text(
            text = text,
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurface
        )
    }
}
