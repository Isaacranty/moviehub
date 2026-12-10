package com.example.myapplication.data.models

import java.time.LocalDate

enum class SubscriberStatus {
    ACTIVE,
    SUSPENDED,
    CUTOFF
}

enum class InvoiceStatus {
    PAID,
    UNPAID,
    OVERDUE
}

enum class PaymentMethod {
    MPESA,
    CREDIT_CARD,
    BANK_TRANSFER,
    CASH
}

data class Customer(
    val id: Int,
    val accountNumber: String,
    val fullName: String,
    val phoneNumber: String,
    val email: String,
    val address: String,
    val status: SubscriberStatus,
    val pppoeUsername: String,
    val pppoePassword: String
)

data class ServicePackage(
    val id: Int,
    val name: String,
    val downloadSpeedMbps: Int,
    val uploadSpeedMbps: Int,
    val price: Double,
    val validityDays: Int = 30,
    val description: String,
    val isPopular: Boolean = false
)

data class Subscription(
    val id: Int,
    val customerId: Int,
    val servicePackage: ServicePackage,
    val startDate: String,
    val endDate: String,
    val daysRemaining: Int,
    val status: SubscriberStatus,
    val dataUsedGb: Double,
    val dataLimitGb: Double? = null // null means Unlimited
)

data class Invoice(
    val id: Int,
    val invoiceNumber: String,
    val subscriptionName: String,
    val amount: Double,
    val tax: Double = 0.00,
    val totalAmount: Double,
    val dueDate: String,
    val status: InvoiceStatus
)

data class RouterInfo(
    val id: Int,
    val name: String,
    val ipAddress: String,
    val status: String, // ONLINE / OFFLINE
    val activeSessions: Int,
    val cpuLoadPercentage: Int,
    val uptimeHours: Int
)

data class IspOverviewStats(
    val totalSubscribers: Int,
    val activeSubscribers: Int,
    val cutoffSubscribers: Int,
    val monthlyRevenue: Double,
    val activeRouters: Int
)
