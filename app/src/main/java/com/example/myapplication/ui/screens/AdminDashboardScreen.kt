package com.example.myapplication.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.myapplication.data.models.Customer
import com.example.myapplication.data.models.IspOverviewStats
import com.example.myapplication.data.models.RouterInfo
import com.example.myapplication.data.models.SubscriberStatus

@Composable
fun AdminDashboardScreen(
    stats: IspOverviewStats,
    routers: List<RouterInfo>,
    customers: List<Customer>,
    onToggleStatus: (Int) -> Unit
) {
    var selectedCustomerForDialog by remember { mutableStateOf<Customer?>(null) }
    val scrollState = rememberScrollState()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .verticalScroll(scrollState)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(
                    text = "ISP Operator Panel",
                    fontSize = 22.sp,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = "Realtime Network & Subscriber Management",
                    fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            Surface(
                color = MaterialTheme.colorScheme.tertiaryContainer,
                shape = RoundedCornerShape(50)
            ) {
                Text(
                    text = "ADMIN MODE",
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.onTertiaryContainer
                )
            }
        }

        // Metrics Grid (2x2)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            MetricCard(
                title = "Total Revenue",
                value = "$${stats.monthlyRevenue}",
                icon = Icons.Default.AttachMoney,
                containerColor = MaterialTheme.colorScheme.primaryContainer,
                modifier = Modifier.weight(1f)
            )
            MetricCard(
                title = "Active Users",
                value = "${stats.activeSubscribers} / ${stats.totalSubscribers}",
                icon = Icons.Default.People,
                containerColor = MaterialTheme.colorScheme.secondaryContainer,
                modifier = Modifier.weight(1f)
            )
        }

        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            MetricCard(
                title = "Cutoff / Suspended",
                value = "${stats.cutoffSubscribers}",
                icon = Icons.Default.Block,
                containerColor = MaterialTheme.colorScheme.errorContainer,
                modifier = Modifier.weight(1f)
            )
            MetricCard(
                title = "Core Routers",
                value = "${stats.activeRouters} Online",
                icon = Icons.Default.Router,
                containerColor = MaterialTheme.colorScheme.surfaceVariant,
                modifier = Modifier.weight(1f)
            )
        }

        // Routers Status Section
        Text(text = "Gateway Routers & RADIUS NAS", fontSize = 16.sp, fontWeight = FontWeight.Bold)

        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            routers.forEach { router ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(14.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column {
                            Text(router.name, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                            Text("IP: ${router.ipAddress} • Uptime: ${router.uptimeHours}h", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Column(horizontalAlignment = Alignment.End) {
                            Surface(
                                color = Color(0xFFE8F5E9),
                                shape = RoundedCornerShape(50)
                            ) {
                                Text(
                                    router.status,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                    fontSize = 10.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = Color(0xFF2E7D32)
                                )
                            }
                            Spacer(Modifier.height(4.dp))
                            Text("${router.activeSessions} Active Sessions", fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
            }
        }

        // Subscriber Management Table / List
        Text(text = "Subscriber Management", fontSize = 16.sp, fontWeight = FontWeight.Bold)

        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            customers.forEach { cust ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column {
                                Text(cust.fullName, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                                Text("Acc: ${cust.accountNumber} • ${cust.phoneNumber}", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            StatusChip(status = cust.status)
                        }

                        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            TextButton(
                                onClick = { selectedCustomerForDialog = cust }
                            ) {
                                Icon(Icons.Default.VpnKey, contentDescription = null, modifier = Modifier.size(16.dp))
                                Spacer(Modifier.width(4.dp))
                                Text("PPPoE Keys", fontSize = 12.sp)
                            }

                            Button(
                                onClick = { onToggleStatus(cust.id) },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = if (cust.status == SubscriberStatus.ACTIVE) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary
                                ),
                                shape = RoundedCornerShape(8.dp),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)
                            ) {
                                Text(if (cust.status == SubscriberStatus.ACTIVE) "Suspend Access" else "Activate Access", fontSize = 12.sp)
                            }
                        }
                    }
                }
            }
        }
    }

    // PPPoE Credentials Dialog
    selectedCustomerForDialog?.let { cust ->
        AlertDialog(
            onDismissRequest = { selectedCustomerForDialog = null },
            title = { Text("PPPoE / RADIUS Credentials") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Customer: ${cust.fullName}")
                    Text("PPPoE Login Username: ${cust.pppoeUsername}", fontWeight = FontWeight.Bold)
                    Text("PPPoE Password: ${cust.pppoePassword}", fontWeight = FontWeight.Bold)
                    Text("Address: ${cust.address}", fontSize = 12.sp)
                }
            },
            confirmButton = {
                TextButton(onClick = { selectedCustomerForDialog = null }) {
                    Text("Close")
                }
            }
        )
    }
}

@Composable
fun MetricCard(
    title: String,
    value: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    containerColor: Color,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = containerColor)
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Icon(imageVector = icon, contentDescription = title, modifier = Modifier.size(22.dp))
            Text(text = value, fontSize = 18.sp, fontWeight = FontWeight.Bold)
            Text(text = title, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
