package com.example.myapplication.ui.screens

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.myapplication.data.models.InvoiceStatus
import com.example.myapplication.ui.viewmodel.IspViewModel

enum class IspNavigationTab(val title: String, val icon: androidx.compose.ui.graphics.vector.ImageVector) {
    HOME("Home", Icons.Default.Home),
    PACKAGES("Plans", Icons.Default.Speed),
    INVOICES("Invoices", Icons.Default.ReceiptLong),
    CINESPORT("Hub", Icons.Default.LiveTv),
    ADMIN("Admin", Icons.Default.AdminPanelSettings),
    SUPPORT("Support", Icons.Default.HeadsetMic)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(
    viewModel: IspViewModel = viewModel()
) {
    var selectedTab by remember { mutableStateOf(IspNavigationTab.HOME) }

    val currentCustomer by viewModel.currentCustomer.collectAsState()
    val currentSubscription by viewModel.currentSubscription.collectAsState()
    val invoices by viewModel.invoices.collectAsState()
    val routers by viewModel.routers.collectAsState()
    val allCustomers by viewModel.allCustomers.collectAsState()

    val unpaidInvoice = invoices.find { it.status == InvoiceStatus.UNPAID }

    Scaffold(
        bottomBar = {
            NavigationBar {
                IspNavigationTab.entries.forEach { tab ->
                    NavigationBarItem(
                        selected = selectedTab == tab,
                        onClick = { selectedTab = tab },
                        icon = { Icon(imageVector = tab.icon, contentDescription = tab.title) },
                        label = { Text(tab.title) }
                    )
                }
            }
        }
    ) { innerPadding ->
        Surface(
            modifier = Modifier.padding(innerPadding)
        ) {
            when (selectedTab) {
                IspNavigationTab.HOME -> CustomerHomeScreen(
                    customer = currentCustomer,
                    subscription = currentSubscription,
                    unpaidInvoice = unpaidInvoice,
                    onNavigateToInvoices = { selectedTab = IspNavigationTab.INVOICES },
                    onNavigateToPackages = { selectedTab = IspNavigationTab.PACKAGES }
                )
                IspNavigationTab.PACKAGES -> ServicePackagesScreen(
                    currentPackageId = currentSubscription.servicePackage.id,
                    availablePackages = viewModel.availablePackages,
                    onUpgradePackage = { packageId ->
                        viewModel.upgradePackage(packageId)
                    }
                )
                IspNavigationTab.INVOICES -> InvoicesScreen(
                    invoices = invoices,
                    onPayInvoice = { invoiceId, method ->
                        viewModel.payInvoice(invoiceId, method)
                    }
                )
                IspNavigationTab.CINESPORT -> CineSportHubScreen()
                IspNavigationTab.ADMIN -> AdminDashboardScreen(
                    stats = viewModel.getStats(),
                    routers = routers,
                    customers = allCustomers,
                    onToggleStatus = { customerId ->
                        viewModel.toggleCustomerStatus(customerId)
                    }
                )
                IspNavigationTab.SUPPORT -> SupportProfileScreen(
                    customer = currentCustomer
                )
            }
        }
    }
}
