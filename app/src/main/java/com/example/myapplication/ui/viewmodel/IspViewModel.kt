package com.example.myapplication.ui.viewmodel

import androidx.lifecycle.ViewModel
import com.example.myapplication.data.models.*
import com.example.myapplication.data.repository.IspRepository
import kotlinx.coroutines.flow.StateFlow

class IspViewModel(
    private val repository: IspRepository = IspRepository()
) : ViewModel() {

    val currentCustomer: StateFlow<Customer> = repository.currentCustomer
    val currentSubscription: StateFlow<Subscription> = repository.currentSubscription
    val invoices: StateFlow<List<Invoice>> = repository.invoices
    val availablePackages: List<ServicePackage> get() = repository.availablePackages
    val routers: StateFlow<List<RouterInfo>> = repository.routers
    val allCustomers: StateFlow<List<Customer>> = repository.allCustomers

    fun getStats(): IspOverviewStats = repository.getStats()

    fun payInvoice(invoiceId: Int, paymentMethod: PaymentMethod): Boolean {
        return repository.payInvoice(invoiceId, paymentMethod)
    }

    fun upgradePackage(packageId: Int) {
        repository.upgradePackage(packageId)
    }

    fun toggleCustomerStatus(customerId: Int) {
        repository.toggleCustomerStatus(customerId)
    }
}
