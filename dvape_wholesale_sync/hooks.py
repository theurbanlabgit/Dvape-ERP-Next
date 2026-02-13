app_name = "dvape_wholesale_sync"
app_title = "DVape Wholesale Sync"
app_publisher = "DVape"
app_description = "Wholesale price sync between ERPNext and WooCommerce"
app_email = "dev@dvape.local"
app_license = "MIT"

# Ensure requests is available (declared in pyproject)

doc_events = {
    "Item Price": {
        "on_update": "dvape_wholesale_sync.api.enqueue_wholesale_sync"
    }
}
