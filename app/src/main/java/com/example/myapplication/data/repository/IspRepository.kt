package com.example.myapplication.data.repository

import com.example.myapplication.data.models.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

class IspRepository {

    private val _availablePackages = listOf(
        ServicePackage(
            id = 1,
            name = "Bronze Starter",
            downloadSpeedMbps = 10,
            uploadSpeedMbps = 5,
            price = 25.00,
            validityDays = 30,
            description = "Ideal for browsing, HD streaming on 2 devices, and email.",
            isPopular = false
        ),
        ServicePackage(
            id = 2,
            name = "Silver Fiber",
            downloadSpeedMbps = 25,
            uploadSpeedMbps = 12,
            price = 45.00,
            validityDays = 30,
            description = "Great for households with 4k streaming, gaming, and remote work.",
            isPopular = true
        ),
        ServicePackage(
            id = 3,
            name = "Gold Ultra",
            downloadSpeedMbps = 50,
            uploadSpeedMbps = 25,
            price = 75.00,
            validityDays = 30,
            description = "High speed for heavy downloads, multiple 4K streams, and smart homes.",
            isPopular = false
        ),
        ServicePackage(
            id = 4,
            name = "Platinum Giga",
            downloadSpeedMbps = 100,
            uploadSpeedMbps = 50,
            price = 120.00,
            validityDays = 30,
            description = "Ultimate enterprise gigabit performance with priority SLA support.",
            isPopular = false
        )
    )

    private val _currentCustomer = MutableStateFlow(
        Customer(
            id = 1,
            accountNumber = "ISP-1001",
            fullName = "John Doe",
            phoneNumber = "+1 (555) 234-5678",
            email = "john.doe@example.com",
            address = "123 Main St, Suite 4B",
            status = SubscriberStatus.ACTIVE,
            pppoeUsername = "john_pppoe",
            pppoePassword = "pass1234"
        )
    )

    private val _currentSubscription = MutableStateFlow(
        Subscription(
            id = 1,
            customerId = 1,
            servicePackage = _availablePackages[0], // Bronze 10Mbps
            startDate = "2026-02-01",
            endDate = "2026-03-03",
            daysRemaining = 12,
            status = SubscriberStatus.ACTIVE,
            dataUsedGb = 142.8,
            dataLimitGb = null // Unlimited
        )
    )

    private val _invoices = MutableStateFlow(
        listOf(
            Invoice(
                id = 1,
                invoiceNumber = "INV-2026-001",
                subscriptionName = "Bronze Starter (10 Mbps)",
                amount = 25.00,
                tax = 0.00,
                totalAmount = 25.00,
                dueDate = "2026-03-01",
                status = InvoiceStatus.UNPAID
            ),
            Invoice(
                id = 2,
                invoiceNumber = "INV-2026-000",
                subscriptionName = "Bronze Starter (10 Mbps)",
                amount = 25.00,
                tax = 0.00,
                totalAmount = 25.00,
                dueDate = "2026-02-01",
                status = InvoiceStatus.PAID
            )
        )
    )

    private val _routers = MutableStateFlow(
        listOf(
            RouterInfo(
                id = 1,
                name = "Core Gateway MikroTik",
                ipAddress = "192.168.88.1",
                status = "ONLINE",
                activeSessions = 142,
                cpuLoadPercentage = 18,
                uptimeHours = 720
            ),
            RouterInfo(
                id = 2,
                name = "North Sector OLT Node",
                ipAddress = "10.0.10.1",
                status = "ONLINE",
                activeSessions = 89,
                cpuLoadPercentage = 24,
                uptimeHours = 480
            )
        )
    )

    private val _allCustomers = MutableStateFlow(
        listOf(
            _currentCustomer.value,
            Customer(
                id = 2,
                accountNumber = "ISP-1002",
                fullName = "Jane Smith",
                phoneNumber = "+1 (555) 987-6543",
                email = "jane.smith@example.com",
                address = "456 Oak Ave, Apt 12",
                status = SubscriberStatus.ACTIVE,
                pppoeUsername = "jane_fiber",
                pppoePassword = "securePass99"
            ),
            Customer(
                id = 3,
                accountNumber = "ISP-1003",
                fullName = "Robert Johnson",
                phoneNumber = "+1 (555) 456-7890",
                email = "robert.j@example.com",
                address = "789 Pine Rd",
                status = SubscriberStatus.CUTOFF,
                pppoeUsername = "robert_pppoe",
                pppoePassword = "pass9876"
            )
        )
    )

    val currentCustomer: StateFlow<Customer> = _currentCustomer.asStateFlow()
    val currentSubscription: StateFlow<Subscription> = _currentSubscription.asStateFlow()
    val invoices: StateFlow<List<Invoice>> = _invoices.asStateFlow()
    val availablePackages: List<ServicePackage> get() = _availablePackages
    val routers: StateFlow<List<RouterInfo>> = _routers.asStateFlow()
    val allCustomers: StateFlow<List<Customer>> = _allCustomers.asStateFlow()

    fun getStats(): IspOverviewStats {
        val total = _allCustomers.value.size
        val active = _allCustomers.value.count { it.status == SubscriberStatus.ACTIVE }
        val cutoff = _allCustomers.value.count { it.status == SubscriberStatus.CUTOFF || it.status == SubscriberStatus.SUSPENDED }
        val revenue = _invoices.value.filter { it.status == InvoiceStatus.PAID }.sumOf { it.totalAmount }
        val activeRoutersCount = _routers.value.count { it.status == "ONLINE" }
        return IspOverviewStats(total, active, cutoff, revenue + 1250.00, activeRoutersCount)
    }

    fun payInvoice(invoiceId: Int, paymentMethod: PaymentMethod): Boolean {
        _invoices.update { list ->
            list.map { inv ->
                if (inv.id == invoiceId) {
                    inv.copy(status = InvoiceStatus.PAID)
                } else inv
            }
        }
        // Restore/Ensure active subscription
        _currentSubscription.update { sub ->
            sub.copy(
                status = SubscriberStatus.ACTIVE,
                daysRemaining = sub.daysRemaining + 30
            )
        }
        _currentCustomer.update { cust ->
            cust.copy(status = SubscriberStatus.ACTIVE)
        }
        return true
    }

    fun upgradePackage(packageId: Int) {
        val selectedPkg = _availablePackages.find { it.id == packageId } ?: return
        _currentSubscription.update { sub ->
            sub.copy(servicePackage = selectedPkg)
        }
    }

    fun toggleCustomerStatus(customerId: Int) {
        _allCustomers.update { list ->
            list.map { cust ->
                if (cust.id == customerId) {
                    val newStatus = if (cust.status == SubscriberStatus.ACTIVE) SubscriberStatus.SUSPENDED else SubscriberStatus.ACTIVE
                    if (cust.id == _currentCustomer.value.id) {
                        _currentCustomer.value = cust.copy(status = newStatus)
                    }
                    cust.copy(status = newStatus)
                } else cust
            }
        }
    }
}
