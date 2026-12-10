package com.example.myapplication.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CreditCard
import androidx.compose.material.icons.filled.PhoneAndroid
import androidx.compose.material.icons.filled.Receipt
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.myapplication.data.models.Invoice
import com.example.myapplication.data.models.InvoiceStatus
import com.example.myapplication.data.models.PaymentMethod

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun InvoicesScreen(
    invoices: List<Invoice>,
    onPayInvoice: (Int, PaymentMethod) -> Unit
) {
    var selectedFilter by remember { mutableStateOf("ALL") }
    var invoiceToPay by remember { mutableStateOf<Invoice?>(null) }
    var showPaymentSheet by remember { mutableStateOf(false) }

    val filteredInvoices = remember(invoices, selectedFilter) {
        when (selectedFilter) {
            "UNPAID" -> invoices.filter { it.status == InvoiceStatus.UNPAID }
            "PAID" -> invoices.filter { it.status == InvoiceStatus.PAID }
            else -> invoices
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(
            text = "Billing & Invoices",
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold
        )

        // Filter Chips
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(
                selected = selectedFilter == "ALL",
                onClick = { selectedFilter = "ALL" },
                label = { Text("All (${invoices.size})") }
            )
            FilterChip(
                selected = selectedFilter == "UNPAID",
                onClick = { selectedFilter = "UNPAID" },
                label = { Text("Unpaid (${invoices.count { it.status == InvoiceStatus.UNPAID }})") }
            )
            FilterChip(
                selected = selectedFilter == "PAID",
                onClick = { selectedFilter = "PAID" },
                label = { Text("Paid (${invoices.count { it.status == InvoiceStatus.PAID }})") }
            )
        }

        if (filteredInvoices.isEmpty()) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
                contentAlignment = Alignment.Center
            ) {
                Text("No invoices found.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else {
            LazyColumn(
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                items(filteredInvoices) { inv ->
                    InvoiceCard(
                        invoice = inv,
                        onPayClick = {
                            invoiceToPay = inv
                            showPaymentSheet = true
                        }
                    )
                }
            }
        }
    }

    // Payment Gateway Bottom Sheet Modal
    if (showPaymentSheet && invoiceToPay != null) {
        ModalBottomSheet(
            onDismissRequest = { showPaymentSheet = false }
        ) {
            PaymentBottomSheetContent(
                invoice = invoiceToPay!!,
                onCompletePayment = { method ->
                    onPayInvoice(invoiceToPay!!.id, method)
                    showPaymentSheet = false
                    invoiceToPay = null
                }
            )
        }
    }
}

@Composable
fun InvoiceCard(
    invoice: Invoice,
    onPayClick: () -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp)
    ) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Default.Receipt,
                        contentDescription = "Invoice",
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Text(
                        text = invoice.invoiceNumber,
                        fontWeight = FontWeight.Bold,
                        fontSize = 16.sp
                    )
                }
                InvoiceStatusChip(status = invoice.status)
            }

            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Column {
                    Text(text = "Subscription:", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(text = invoice.subscriptionName, fontSize = 13.sp, fontWeight = FontWeight.Medium)
                    Spacer(modifier = Modifier.height(4.dp))
                    Text(text = "Due Date:", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(text = invoice.dueDate, fontSize = 13.sp)
                }
                Column(horizontalAlignment = Alignment.End) {
                    Text(text = "Total Amount:", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(
                        text = "$${invoice.totalAmount}",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary
                    )
                }
            }

            if (invoice.status == InvoiceStatus.UNPAID) {
                Button(
                    onClick = onPayClick,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(10.dp)
                ) {
                    Text("Pay $${invoice.totalAmount} Now")
                }
            }
        }
    }
}

@Composable
fun InvoiceStatusChip(status: InvoiceStatus) {
    val (bgColor, textColor, text) = when (status) {
        InvoiceStatus.PAID -> Triple(Color(0xFFE8F5E9), Color(0xFF2E7D32), "PAID")
        InvoiceStatus.UNPAID -> Triple(Color(0xFFFFF3E0), Color(0xFFE65100), "UNPAID")
        InvoiceStatus.OVERDUE -> Triple(Color(0xFFFFEBEE), Color(0xFFC62828), "OVERDUE")
    }

    Surface(
        color = bgColor,
        shape = RoundedCornerShape(50)
    ) {
        Text(
            text = text,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 2.dp),
            fontSize = 11.sp,
            fontWeight = FontWeight.Bold,
            color = textColor
        )
    }
}

@Composable
fun PaymentBottomSheetContent(
    invoice: Invoice,
    onCompletePayment: (PaymentMethod) -> Unit
) {
    var selectedMethod by remember { mutableStateOf(PaymentMethod.MPESA) }
    var phoneNumber by remember { mutableStateOf("0712345678") }
    var cardNumber by remember { mutableStateOf("4532 •••• •••• 8892") }
    var isProcessing by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(
            text = "Payment Gateway Checkout",
            fontSize = 20.sp,
            fontWeight = FontWeight.Bold
        )
        Text(
            text = "Paying Invoice ${invoice.invoiceNumber} ($${invoice.totalAmount})",
            fontSize = 14.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        Text("Select Payment Method:", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            OutlinedButton(
                onClick = { selectedMethod = PaymentMethod.MPESA },
                modifier = Modifier.weight(1f),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = if (selectedMethod == PaymentMethod.MPESA) MaterialTheme.colorScheme.primaryContainer else Color.Transparent
                )
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.PhoneAndroid, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("M-Pesa")
                }
            }
            OutlinedButton(
                onClick = { selectedMethod = PaymentMethod.CREDIT_CARD },
                modifier = Modifier.weight(1f),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = if (selectedMethod == PaymentMethod.CREDIT_CARD) MaterialTheme.colorScheme.primaryContainer else Color.Transparent
                )
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.CreditCard, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("Card")
                }
            }
        }

        if (selectedMethod == PaymentMethod.MPESA) {
            OutlinedTextField(
                value = phoneNumber,
                onValueChange = { phoneNumber = it },
                label = { Text("M-Pesa Phone Number") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true
            )
            Text(
                text = "An STK push prompt will be sent to your mobile phone to complete payment.",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        } else {
            OutlinedTextField(
                value = cardNumber,
                onValueChange = { cardNumber = it },
                label = { Text("Card Number") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true
            )
        }

        Spacer(modifier = Modifier.height(8.dp))

        Button(
            onClick = {
                isProcessing = true
                onCompletePayment(selectedMethod)
            },
            enabled = !isProcessing,
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp)
        ) {
            if (isProcessing) {
                CircularProgressIndicator(modifier = Modifier.size(20.dp), color = Color.White)
            } else {
                Text("Confirm & Pay $${invoice.totalAmount}")
            }
        }
    }
}
