// Wait for the DOM to be fully loaded
document.addEventListener('DOMContentLoaded', function() {
    initScrollAnimations();
    initLoadingStates();
    initMicroInteractions();
    initializeImageGallery();
    
    // Initialize dropdown functionality
    reattachDropdownListeners();
    initializeModernDropdowns();
    
    // Handle save property button click
    const savePropertyBtn = document.getElementById('save-property-btn');
    if (savePropertyBtn) {
        // Check initial saved status
        checkSavedStatus();
        
        savePropertyBtn.addEventListener('click', function() {
            toggleSaveProperty();
        });
    }

    // Function to check if property is already saved
    async function checkSavedStatus() {
        const savePropertyBtn = document.getElementById('save-property-btn');
        if (!savePropertyBtn || !window.propertyData?.address) return;
        
        try {
            const response = await fetch(`/user/api/property/saved_status?address=${encodeURIComponent(window.propertyData.address)}`);
            const data = await response.json();
            
            if (data.is_saved) {
                updateButtonToSaved();
            } else {
                updateButtonToUnsaved();
            }
        } catch (error) {
            console.error('Error checking saved status:', error);
        }
    }

    // Function to toggle save/unsave
    async function toggleSaveProperty() {
        const savePropertyBtn = document.getElementById('save-property-btn');
        const messageElement = document.getElementById('property-message');
        
        if (!window.propertyData?.address) {
            showMessage(messageElement, 'No property data available to save.', 'error');
            return;
        }
        
        // Disable button during request
        savePropertyBtn.disabled = true;
        savePropertyBtn.classList.add('loading');
        
        try {
            // Enhanced property data collection with comprehensive image capture
            const enhancedPropertyData = {
                ...window.propertyData,
                // Capture all property images from the page
                primary_photo: extractPrimaryPhoto(),
                photos: extractAllPhotos(),
                alt_photos: extractAltPhotos(),
                // Include address components for better structure
                full_street_line: window.propertyData.full_street_line || '',
                city: window.propertyData.city || '',
                state: window.propertyData.state || '',
                zip_code: window.propertyData.zip_code || ''
            };
            
            // Enhanced calculations data with all available metrics
            const enhancedCalculations = {
                ...window.calculationsData || {},
                // Add any additional calculations from the page
                capture_timestamp: new Date().toISOString(),
                page_url: window.location.href
            };
            
            const data = {
                address: enhancedPropertyData.address,
                property_data: enhancedPropertyData,
                calculations: enhancedCalculations,
                notes: ''
            };
            
            console.log('[SAVE] Sending enhanced property data:', {
                property_data_keys: Object.keys(enhancedPropertyData),
                calculations_keys: Object.keys(enhancedCalculations),
                image_count: enhancedPropertyData.photos?.length || 0
            });
            
            const response = await fetch('/user/api/property/toggle_save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (result.success) {
                if (result.is_saved) {
                    updateButtonToSaved();
                    showMessage(messageElement, 'Property saved with all images and metrics!', 'success');
                } else {
                    updateButtonToUnsaved();
                    showMessage(messageElement, 'Property removed from saved list.', 'success');
                }
            } else {
                showMessage(messageElement, result.error || 'Failed to update property.', 'error');
            }
        } catch (error) {
            console.error('Error toggling save status:', error);
            showMessage(messageElement, 'An error occurred. Please try again.', 'error');
        } finally {
            savePropertyBtn.disabled = false;
            savePropertyBtn.classList.remove('loading');
        }
    }

    // Enhanced image extraction functions
    function extractPrimaryPhoto() {
        try {
            // Try to get the main property image
            const mainImage = document.getElementById('main-property-image');
            if (mainImage && mainImage.src) {
                return mainImage.src;
            }
            
            // Fallback to first image in gallery
            const firstImage = document.querySelector('.thumbnail-image');
            if (firstImage && firstImage.src) {
                return firstImage.src;
            }
            
            return null;
        } catch (error) {
            console.error('Error extracting primary photo:', error);
            return null;
        }
    }

    function extractAllPhotos() {
        try {
            const photos = [];
            
            // Get main image
            const mainImage = document.getElementById('main-property-image');
            if (mainImage && mainImage.src) {
                photos.push(mainImage.src);
            }
            
            // Get all thumbnail images
            const thumbnails = document.querySelectorAll('.thumbnail-image');
            thumbnails.forEach(thumb => {
                if (thumb.src && !photos.includes(thumb.src)) {
                    photos.push(thumb.src);
                }
            });
            
            // Get any other property images from the page
            const otherImages = document.querySelectorAll('img[alt*="Property"]');
            otherImages.forEach(img => {
                if (img.src && !photos.includes(img.src)) {
                    photos.push(img.src);
                }
            });
            
            console.log(`[SAVE] Extracted ${photos.length} property images`);
            return photos;
        } catch (error) {
            console.error('Error extracting all photos:', error);
            return [];
        }
    }

    function extractAltPhotos() {
        try {
            const photos = extractAllPhotos();
            const primaryPhoto = extractPrimaryPhoto();
            
            // Filter out primary photo and join with commas
            const altPhotos = photos.filter(photo => photo !== primaryPhoto);
            return altPhotos.join(', ');
        } catch (error) {
            console.error('Error extracting alt photos:', error);
            return '';
        }
    }

    // Update button to saved state
    function updateButtonToSaved() {
        const savePropertyBtn = document.getElementById('save-property-btn');
        const btnText = savePropertyBtn.querySelector('.save-btn-text');
        
        savePropertyBtn.classList.add('saved');
        savePropertyBtn.setAttribute('data-tooltip', 'Remove this property from your saved list');
        btnText.textContent = 'Saved';
    }

    // Update button to unsaved state
    function updateButtonToUnsaved() {
        const savePropertyBtn = document.getElementById('save-property-btn');
        const btnText = savePropertyBtn.querySelector('.save-btn-text');
        
        savePropertyBtn.classList.remove('saved');
        savePropertyBtn.setAttribute('data-tooltip', 'Save this property to your account');
        btnText.textContent = 'Save Property';
    }

    // Function to show message
    function showMessage(element, message, type) {
        if (element) {
            // Log the message for debugging
            console.log(`Showing message: ${message} (${type})`);

            // Set the message text
            element.textContent = message;

            // Set the appropriate class based on the message type
            element.className = 'save-property-message';
            if (type) {
                element.classList.add(type);
            }

            // Make sure the element is visible
            element.style.display = 'block';

            // For success messages, keep them visible longer
            const timeout = type === 'success' ? 8000 : 5000;

            // Hide message after timeout
            setTimeout(() => {
                // Fade out effect
                element.style.opacity = '0';
                setTimeout(() => {
                    element.style.display = 'none';
                    element.style.opacity = '1'; // Reset opacity for next time
                }, 500);
            }, timeout);

            // Also log to console for debugging
            if (type === 'error') {
                console.error('Message:', message);
            } else if (type === 'success') {
                console.log('Success:', message);
            } else {
                console.info('Info:', message);
            }
        } else {
            // Log an error if the element is not found
            console.error('Message element not found');
            // Try to create a fallback message element
            try {
                const fallbackElement = document.createElement('div');
                fallbackElement.className = 'save-property-message ' + (type || '');
                fallbackElement.textContent = message;
                fallbackElement.style.position = 'fixed';
                fallbackElement.style.top = '20px';
                fallbackElement.style.right = '20px';
                fallbackElement.style.zIndex = '9999';
                fallbackElement.style.padding = '10px 15px';
                fallbackElement.style.borderRadius = '5px';
                fallbackElement.style.backgroundColor = type === 'error' ? '#f8d7da' : 
                                                       type === 'success' ? '#d4edda' : '#cce5ff';
                fallbackElement.style.color = type === 'error' ? '#721c24' : 
                                             type === 'success' ? '#155724' : '#004085';
                document.body.appendChild(fallbackElement);

                setTimeout(() => {
                    fallbackElement.style.opacity = '0';
                    setTimeout(() => {
                        document.body.removeChild(fallbackElement);
                    }, 500);
                }, 5000);
            } catch (e) {
                console.error('Could not create fallback message element:', e);
                alert(message); // Last resort
            }
        }
    }


    // Check if we have updated property data in localStorage
    const updatedPropertyData = localStorage.getItem('updatedPropertyData');

    // Always use the updated data if it's available and we're on the results page
    if (updatedPropertyData && document.querySelector('.results-container')) {
        console.log('Using updated property data from localStorage');
        const data = JSON.parse(updatedPropertyData);

        // Update the page with the new data
        updatePageWithNewData(data);

        // Don't clear the localStorage to allow for multiple successive updates
        // Instead, store the data in a global variable for future updates
        window.lastUpdatedData = data;
    }

    // Function to update the page with new data
    function updatePageWithNewData(data) {
        console.log('[PAGE_UPDATE] Starting page update with new data');
        
        if (!data) {
            console.error('[PAGE_UPDATE] No data provided');
            return;
        }

        console.log('[PAGE_UPDATE] Updating window.propertyData');
        window.propertyData = {
            ...window.propertyData,
            ...data
        };

        console.log('[PAGE_UPDATE] Updated property data structure');

        try {
            updateDisplayedValues(data);
            console.log('[PAGE_UPDATE] Display values updated');
        } catch (error) {
            console.error('[PAGE_UPDATE] Error updating display values:', error);
        }

        try {
            updateOtherElements(data);
            console.log('[PAGE_UPDATE] Other elements updated');
        } catch (error) {
            console.error('[PAGE_UPDATE] Error updating other elements:', error);
        }

        try {
            reattachMetricClickListeners();
            reattachDropdownListeners();
            console.log('[PAGE_UPDATE] Event listeners reattached');
        } catch (error) {
            console.error('[PAGE_UPDATE] Error reattaching listeners:', error);
        }

        console.log('[PAGE_UPDATE] Page update completed');
    }

    // Function to reattach dropdown event listeners (Modern + Legacy)
    function reattachDropdownListeners() {
        console.log('[DROPDOWN] Reattaching dropdown listeners...');
        
        // Handle modern dropdowns
        const modernDropdownToggles = document.querySelectorAll('.modern-dropdown-toggle');
        console.log('[DROPDOWN] Found', modernDropdownToggles.length, 'modern dropdown toggles');
        
        modernDropdownToggles.forEach(toggle => {
            // Remove existing event listeners
            const newToggle = toggle.cloneNode(true);
            toggle.parentNode.replaceChild(newToggle, toggle);

            // Add new event listener
            newToggle.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                console.log('[DROPDOWN] Modern dropdown clicked');
                
                this.classList.toggle('active');
                const dropdownContent = this.nextElementSibling;
                if (dropdownContent && dropdownContent.classList.contains('show')) {
                    dropdownContent.classList.remove('show');
                } else if (dropdownContent) {
                    // Close other open dropdowns
                    document.querySelectorAll('.modern-dropdown-content.show').forEach(content => {
                        if (content !== dropdownContent) {
                            content.classList.remove('show');
                            content.previousElementSibling.classList.remove('active');
                        }
                    });
                    dropdownContent.classList.add('show');
                }
            });
        });

        // Handle legacy dropdowns
        const dropdownToggles = document.querySelectorAll('.dropdown-toggle');
        console.log('[DROPDOWN] Found', dropdownToggles.length, 'legacy dropdown toggles');
        
        dropdownToggles.forEach((toggle, index) => {
            console.log('[DROPDOWN] Setting up toggle', index, 'for element:', toggle);
            
            // Remove existing event listeners
            const newToggle = toggle.cloneNode(true);
            toggle.parentNode.replaceChild(newToggle, toggle);

            // Add new event listener
            newToggle.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                console.log('[DROPDOWN] Legacy dropdown clicked:', this);
                
                this.classList.toggle('active');
                const dropdownContent = this.nextElementSibling;
                
                if (dropdownContent) {
                    console.log('[DROPDOWN] Found dropdown content:', dropdownContent);
                    
                    if (dropdownContent.classList.contains('show')) {
                        dropdownContent.classList.remove('show');
                        console.log('[DROPDOWN] Closed dropdown');
                    } else {
                        // Close other open dropdowns first
                        document.querySelectorAll('.dropdown-content.show').forEach(content => {
                            if (content !== dropdownContent) {
                                content.classList.remove('show');
                                content.previousElementSibling.classList.remove('active');
                            }
                        });
                        dropdownContent.classList.add('show');
                        console.log('[DROPDOWN] Opened dropdown');
                    }
                } else {
                    console.log('[DROPDOWN] No dropdown content found');
                }
            });
        });
        
        console.log('[DROPDOWN] Dropdown listeners reattached successfully');
    }

    // Function to reattach click event listeners to metrics
    function reattachMetricClickListeners() {
        const metrics = document.querySelectorAll('.metric');
        metrics.forEach(metric => {
            // Remove existing event listeners
            const newMetric = metric.cloneNode(true);
            metric.parentNode.replaceChild(newMetric, metric);

            // Add new event listener
            newMetric.addEventListener('click', function() {
                const details = this.querySelector('.calculation-details');
                if (details) {
                    // Close any other open calculation details
                    document.querySelectorAll('.calculation-details').forEach(detail => {
                        if (detail !== details && detail.style.display === 'block') {
                            detail.style.display = 'none';
                        }
                    });

                    // Toggle this calculation details
                    if (details.style.display === 'none' || details.style.display === '') {
                        details.style.display = 'block';
                    } else {
                        details.style.display = 'none';
                    }
                }
            });
        });

        // Also attach click listeners to cash flow cells
        const cashFlowCells = document.querySelectorAll('.cash-flow-cell');
        cashFlowCells.forEach(cell => {
            // Remove existing event listeners
            const newCell = cell.cloneNode(true);
            cell.parentNode.replaceChild(newCell, cell);

            // Add new event listener
            newCell.addEventListener('click', function() {
                const details = this.querySelector('.calculation-details');
                if (details) {
                    // Close any other open calculation details
                    document.querySelectorAll('.calculation-details').forEach(detail => {
                        if (detail !== details && detail.style.display === 'block') {
                            detail.style.display = 'none';
                        }
                    });

                    // Toggle this calculation details
                    if (details.style.display === 'none' || details.style.display === '') {
                        details.style.display = 'block';
                    } else {
                        details.style.display = 'none';
                    }
                }
            });
        });
    }

    // Initialize modern dropdown system on page load
    initializeModernDropdowns();
    
    // Initial dropdown listeners setup
    reattachDropdownListeners();
    
    // Initialize rent comps dropdown
    initializeRentCompsDropdown();

    // Initialize rent comps dropdown
    function initializeRentCompsDropdown() {
        console.log('[RENT COMPS] Initializing rent comps dropdown...');
        
        // Make toggleRentComps function globally available
        window.toggleRentComps = function() {
            const content = document.getElementById('rentCompsContent');
            const header = document.querySelector('.rent-comps-header');
            const arrow = document.querySelector('.rent-comps-arrow');
            
            if (content && header && arrow) {
                if (content.style.display === 'none' || content.style.display === '') {
                    content.style.display = 'block';
                    header.classList.add('active');
                    arrow.style.transform = 'rotate(180deg)';
                    console.log('[RENT COMPS] Opened dropdown');
                } else {
                    content.style.display = 'none';
                    header.classList.remove('active');
                    arrow.style.transform = 'rotate(0deg)';
                    console.log('[RENT COMPS] Closed dropdown');
                }
            } else {
                console.log('[RENT COMPS] Elements not found');
            }
        };
        
        // Initialize the dropdown state
        const content = document.getElementById('rentCompsContent');
        if (content) {
            content.style.display = 'none';
        }
        
        console.log('[RENT COMPS] Rent comps dropdown initialized');
    }

    // Initialize modern dropdown system
    function initializeModernDropdowns() {
        console.log('[DROPDOWN] Initializing modern dropdown system...');
        
        // Close dropdowns when clicking outside
        document.addEventListener('click', function(event) {
            if (!event.target.closest('.modern-dropdown') && !event.target.closest('.dropdown')) {
                console.log('[DROPDOWN] Clicked outside, closing all dropdowns');
                document.querySelectorAll('.modern-dropdown-content.show').forEach(content => {
                    content.classList.remove('show');
                    content.previousElementSibling.classList.remove('active');
                });
                document.querySelectorAll('.dropdown-content.show').forEach(content => {
                    content.classList.remove('show');
                    content.previousElementSibling.classList.remove('active');
                });
            }
        });

        // Handle escape key to close dropdowns
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape') {
                console.log('[DROPDOWN] Escape key pressed, closing all dropdowns');
                document.querySelectorAll('.modern-dropdown-content.show').forEach(content => {
                    content.classList.remove('show');
                    content.previousElementSibling.classList.remove('active');
                });
                document.querySelectorAll('.dropdown-content.show').forEach(content => {
                    content.classList.remove('show');
                    content.previousElementSibling.classList.remove('active');
                });
            }
        });

        // Also call dropdown listeners setup here to ensure everything is initialized
        reattachDropdownListeners();

        console.log('[DROPDOWN] Modern dropdown system initialized successfully');
    }

    // Function to update all displayed values
    function updateDisplayedValues(data) {
        if (!data || !data.calculations) {
            console.warn('[DISPLAY] No data or calculations provided');
            return;
        }

        console.log('[DISPLAY] Updating displayed values with new data');

        updateMetricValues(data);
        updateRentGapAnalysis(data);
        
        console.log('[DISPLAY] All displayed values updated');
    }

    function updateMetricValues(data) {
        const calc = data.calculations;
        
        const metricUpdates = [
            {
                title: 'Estimated Monthly Rent',
                value: calc.final_estimated_rent,
                format: 'currency'
            },
            {
                title: 'Monthly Mortgage',
                value: calc.estimated_monthly_mortgage,
                format: 'currency'
            },
            {
                title: 'Monthly Expenses',
                value: calc.estimated_monthly_expenses,
                format: 'currency'
            },
            {
                title: 'Monthly Cash Flow',
                value: calc.final_estimated_rent && calc.estimated_monthly_expenses ? 
                       parseFloat(calc.final_estimated_rent) - parseFloat(calc.estimated_monthly_expenses) : null,
                format: 'currency'
            },
            {
                title: 'Estimated Monthly Profit',
                value: calc.final_estimated_rent && calc.estimated_monthly_expenses ? 
                       parseFloat(calc.final_estimated_rent) - parseFloat(calc.estimated_monthly_expenses) : null,
                format: 'currency'
            },
            {
                title: 'Annual Cash Flow',
                value: calc.final_estimated_rent && calc.estimated_monthly_expenses ? 
                       (parseFloat(calc.final_estimated_rent) - parseFloat(calc.estimated_monthly_expenses)) * 12 : null,
                format: 'currency'
            },
            {
                title: 'Cash on Cash Return',
                value: calc.cash_return_per_year && calc.cash_return_per_year['0.2'] !== undefined ? 
                       calc.cash_return_per_year['0.2'] : null,
                format: 'percentage'
            },
            {
                title: 'Operating Expenses',
                value: calc.expense_breakdown && calc.expense_breakdown.operating_expenses ? 
                       calc.expense_breakdown.operating_expenses : null,
                format: 'currency'
            },
            {
                title: 'DSCR Ratio',
                value: calc.dscr_ratio,
                format: 'decimal'
            },
            {
                title: 'DSCR Loan Qualification',
                value: calc.dscr_ratio ? (parseFloat(calc.dscr_ratio) >= 1.25 ? 'Yes' : 'No') : null,
                format: 'text'
            },
            {
                title: 'Cap Rate',
                value: calc.final_estimated_rent && calc.expense_breakdown && calc.expense_breakdown.operating_expenses && calc.purchase_price ? 
                       ((parseFloat(calc.final_estimated_rent) * 12 - parseFloat(calc.expense_breakdown.operating_expenses) * 12) / parseFloat(calc.purchase_price)) * 100 : null,
                format: 'percentage'
            },
            {
                title: 'GRM',
                value: calc.final_estimated_rent && calc.purchase_price ? 
                       parseFloat(calc.purchase_price) / (parseFloat(calc.final_estimated_rent) * 12) : null,
                format: 'decimal'
            }
        ];

        if (calc.future_projections) {
            metricUpdates.push(
                { title: '5-Year Rent', value: calc.future_projections.future_rent_5yr, format: 'currency' },
                { title: '10-Year Rent', value: calc.future_projections.future_rent_10yr, format: 'currency' },
                { title: '5-Year Value', value: calc.future_projections.future_property_value_5yr, format: 'currency' },
                { title: '10-Year Value', value: calc.future_projections.future_property_value_10yr, format: 'currency' },
                { title: '5-Year Loan Balance', value: calc.future_projections.remaining_balance_5yr, format: 'currency' },
                { title: '10-Year Loan Balance', value: calc.future_projections.remaining_balance_10yr, format: 'currency' },
                { title: '5-Year Equity', value: calc.future_projections.projected_equity_5yr, format: 'currency' },
                { title: '10-Year Equity', value: calc.future_projections.projected_equity_10yr, format: 'currency' }
            );
        }

        if (calc.investment_metrics) {
            metricUpdates.push(
                { title: 'Break-Even Rent', value: calc.investment_metrics.break_even_rent, format: 'currency' },
                { title: 'Rent for 5% Return', value: calc.investment_metrics.required_rent_5pct, format: 'currency' },
                { title: 'Rent for 10% Return', value: calc.investment_metrics.required_rent_10pct, format: 'currency' },
                { title: 'Rent for DSCR ≥ 1.25', value: calc.investment_metrics.required_rent_dscr, format: 'currency' }
            );
        }

        const metrics = document.querySelectorAll('.metric-value');
        metrics.forEach(metric => {
            const metricElement = metric.closest('.metric');
            if (!metricElement) return;

            const titleElement = metricElement.querySelector('.metric-title');
            if (!titleElement) return;
            
            const title = titleElement.textContent.trim();
            const update = metricUpdates.find(u => u.title === title);
            
            if (update && update.value !== null && update.value !== undefined) {
                let formattedValue;
                
                switch (update.format) {
                    case 'currency':
                        formattedValue = '$' + parseFloat(update.value).toFixed(2);
                        break;
                    case 'percentage':
                        formattedValue = parseFloat(update.value).toFixed(2) + '%';
                        break;
                    case 'decimal':
                        formattedValue = parseFloat(update.value).toFixed(2);
                        break;
                    case 'text':
                        formattedValue = update.value;
                        break;
                    default:
                        formattedValue = update.value.toString();
                }
                
                metric.textContent = formattedValue;
                updateCalculationDetails(metricElement, data);
                
                // Update CSS classes based on value for glow effects
                updateMetricGlowClass(metricElement, update, title);
            }
        });

        console.log('[DISPLAY] Updated all metric values');
    }

    // Function to update metric CSS classes for glow effects
    function updateMetricGlowClass(metricElement, update, title) {
        if (!metricElement || !update) return;
        
        // Remove existing classes
        metricElement.classList.remove('positive', 'negative', 'neutral');
        
        // Determine appropriate class based on value and metric type
        let cssClass = 'neutral'; // default
        
        if (update.value !== null && update.value !== undefined) {
            const numValue = parseFloat(update.value);
            
            // Special cases for specific metrics
            if (title === 'Monthly Cash Flow' || title === 'Estimated Monthly Profit' || title === 'Annual Cash Flow') {
                // Cash flow metrics: positive if > 0, negative if < 0
                cssClass = numValue > 0 ? 'positive' : numValue < 0 ? 'negative' : 'neutral';
            } else if (title === 'Cash on Cash Return') {
                // CoC Return: positive if > 5%, negative if < 0%, neutral otherwise
                cssClass = numValue > 5 ? 'positive' : numValue < 0 ? 'negative' : 'neutral';
            } else if (title === 'DSCR Ratio') {
                // DSCR: positive if >= 1.25, negative if < 1, neutral between 1-1.25
                cssClass = numValue >= 1.25 ? 'positive' : numValue < 1 ? 'negative' : 'neutral';
            } else if (title === 'DSCR Loan Qualification') {
                // DSCR Qualification: positive if "Yes", negative if "No"
                cssClass = update.value === 'Yes' ? 'positive' : 'negative';
            } else if (title.includes('Equity') || title.includes('Value') || title.includes('Rent')) {
                // Equity, Value, Rent metrics: generally positive (growth metrics)
                cssClass = 'positive';
            } else if (title.includes('Loan Balance') || title.includes('Expenses')) {
                // Loan balance and expenses: neutral (neither good nor bad)
                cssClass = 'neutral';
            } else if (title.includes('Break-Even') || title.includes('Required') || title.includes('Rent for')) {
                // Break-even metrics: neutral (informational)
                cssClass = 'neutral';
            } else {
                // Default: positive if > 0, negative if < 0
                cssClass = numValue > 0 ? 'positive' : numValue < 0 ? 'negative' : 'neutral';
            }
        }
        
        // Apply the appropriate CSS class
        metricElement.classList.add(cssClass);
        
        console.log(`[GLOW] Updated ${title} to ${cssClass} class (value: ${update.value})`);
    }

    // Helper function to update calculation details
    function updateCalculationDetails(metricElement, data) {
        const details = metricElement.querySelector('.calculation-details');
        if (!details) return;

        // Update calculation details based on the metric title
        const titleElement = metricElement.querySelector('.metric-title');
        if (!titleElement) return;
        const title = titleElement.textContent.trim();

        // Update calculation details for specific metrics
        if (title === 'Monthly Mortgage' && data.calculations.purchase_price) {
            // Update the loan amount in the calculation details
            const loanAmountElement = details.querySelector('p:nth-child(2)');
            if (loanAmountElement) {
                const purchasePrice = parseFloat(data.calculations.purchase_price);
                const loanAmount = purchasePrice * 0.8; // 80% of purchase price
                loanAmountElement.textContent = `Loan Amount: $${loanAmount.toLocaleString(undefined, {maximumFractionDigits: 2})}`;
            }
        } else if (title === 'Cash on Cash Return' && data.calculations.purchase_price) {
            // Update the down payment in the calculation details
            const downPaymentElement = details.querySelector('p:nth-child(3)');
            if (downPaymentElement) {
                const purchasePrice = parseFloat(data.calculations.purchase_price);
                const downPayment = purchasePrice * 0.2; // 20% of purchase price
                downPaymentElement.textContent = `Down Payment (20%): $${downPayment.toLocaleString(undefined, {maximumFractionDigits: 2})}`;
            }
        }
    }

    // Function to update the rent gap analysis
    function updateRentGapAnalysis(data) {
        if (!data || !data.calculations || !data.calculations.investment_metrics) return;

        const progressBar = document.querySelector('.progress-bar');
        if (progressBar && data.calculations.final_estimated_rent && data.calculations.investment_metrics.required_rent_dscr) {
            // Calculate the width as a percentage of the scale (0 to max rent)
            const currentRent = parseFloat(data.calculations.final_estimated_rent);
            const maxRent = parseFloat(data.calculations.investment_metrics.required_rent_dscr);
            // Use the same scale as the scale markers (0 to max)
            const percentage = (currentRent / maxRent * 90);
            // Set the width and position the bar to start at 0
            progressBar.style.width = (percentage < 90 ? percentage : 90) + '%';
            progressBar.style.marginLeft = '0'; // Ensure the bar starts at 0
            progressBar.textContent = '$' + currentRent.toFixed(2);
        }

        const markers = document.querySelectorAll('.marker');
        markers.forEach(marker => {
            const markerLabel = marker.querySelector('.marker-label');
            if (!markerLabel) return;
            const label = markerLabel.textContent.trim();

            if (label === 'Break-Even' && data.calculations.investment_metrics.break_even_rent && data.calculations.investment_metrics.required_rent_dscr) {
                const percentage = (parseFloat(data.calculations.investment_metrics.break_even_rent) / parseFloat(data.calculations.investment_metrics.required_rent_dscr) * 90);
                marker.style.left = (percentage < 90 ? percentage : 90) + '%';
                const markerValue = marker.querySelector('.marker-value');
                if (markerValue) {
                    markerValue.textContent = '$' + parseFloat(data.calculations.investment_metrics.break_even_rent).toFixed(2);
                }
            } else if (label === '5% Return' && data.calculations.investment_metrics.required_rent_5pct && data.calculations.investment_metrics.required_rent_dscr) {
                const percentage = (parseFloat(data.calculations.investment_metrics.required_rent_5pct) / parseFloat(data.calculations.investment_metrics.required_rent_dscr) * 90);
                marker.style.left = (percentage < 90 ? percentage : 90) + '%';
                const markerValue = marker.querySelector('.marker-value');
                if (markerValue) {
                    markerValue.textContent = '$' + parseFloat(data.calculations.investment_metrics.required_rent_5pct).toFixed(2);
                }
            } else if (label === '10% Return' && data.calculations.investment_metrics.required_rent_10pct && data.calculations.investment_metrics.required_rent_dscr) {
                const percentage = (parseFloat(data.calculations.investment_metrics.required_rent_10pct) / parseFloat(data.calculations.investment_metrics.required_rent_dscr) * 90);
                marker.style.left = (percentage < 90 ? percentage : 90) + '%';
                const markerValue = marker.querySelector('.marker-value');
                if (markerValue) {
                    markerValue.textContent = '$' + parseFloat(data.calculations.investment_metrics.required_rent_10pct).toFixed(2);
                }
            } else if (label === 'DSCR ≥ 1.25' && data.calculations.investment_metrics.required_rent_dscr) {
                const markerValue = marker.querySelector('.marker-value');
                if (markerValue) {
                    markerValue.textContent = '$' + parseFloat(data.calculations.investment_metrics.required_rent_dscr).toFixed(2);
                }
            }
        });

        // Update the scale
        updateRentGapScale(data);
    }

    // Function to update the rent gap scale
    function updateRentGapScale(data) {
        if (!data || !data.calculations || !data.calculations.investment_metrics || !data.calculations.investment_metrics.required_rent_dscr) return;

        // Get the maximum rent value (DSCR ≥ 1.25 value)
        const maxRent = parseFloat(data.calculations.investment_metrics.required_rent_dscr);

        // Calculate the step size for the scale (divide by 6 to get 7 marks from 0 to max)
        const scaleStep = maxRent / 6;

        // Get all scale marks
        const scaleMarks = document.querySelectorAll('.scale-mark');

        // Update each scale mark
        scaleMarks.forEach((mark, index) => {
            const scaleValue = mark.querySelector('.scale-value');
            if (scaleValue) {
                // Calculate the value for this mark
                const value = index * scaleStep;
                // Update the text
                scaleValue.textContent = '$' + Math.round(value).toLocaleString();
            }
        });
    }

    // Function to update other elements
    function updateOtherElements(data) {
        // Update the note in the Future Projections section
        // Find all h3 elements and then find the one with "Future Projections" text
        const h3Elements = document.querySelectorAll('.card h3');
        let futureProjectionsH3 = null;
        for (const h3 of h3Elements) {
            if (h3.textContent.includes('Future Projections')) {
                futureProjectionsH3 = h3;
                break;
            }
        }

        if (futureProjectionsH3 && data.calculations.future_projections) {
            // Navigate to the note element
            const cardElement = futureProjectionsH3.closest('.card');
            if (cardElement) {
                const noteElement = cardElement.querySelector('.note p');
                if (noteElement) {
                    noteElement.innerHTML = `<i class="fas fa-info-circle"></i> Future projections are based on ${data.calculations.future_projections.rent_growth_rate}% annual rent growth and ${data.calculations.future_projections.property_appreciation_rate}% annual property appreciation. Actual results may vary based on market conditions.`;
                }
            }
        }

        // Update the Break-Even Analysis note
        // Find all h3 elements and then find the one with "Break-Even Analysis" text
        let breakEvenH3 = null;
        for (const h3 of h3Elements) {
            if (h3.textContent.includes('Break-Even Analysis')) {
                breakEvenH3 = h3;
                break;
            }
        }

        if (breakEvenH3 && data.calculations.final_estimated_rent && data.calculations.investment_metrics && data.calculations.investment_metrics.break_even_rent) {
            // Navigate to the note element
            const cardElement = breakEvenH3.closest('.card');
            if (cardElement) {
                const noteElement = cardElement.querySelector('.note p');
                if (noteElement) {
                    const isSufficient = parseFloat(data.calculations.final_estimated_rent) >= parseFloat(data.calculations.investment_metrics.break_even_rent);
                    noteElement.innerHTML = `<i class="fas fa-info-circle"></i> The Break-Even Analysis shows the minimum rent needed to achieve different financial goals. The current estimated rent of $${parseFloat(data.calculations.final_estimated_rent).toFixed(2)} is ${isSufficient ? "sufficient" : "insufficient"} to cover all expenses.`;
                }
            }
        }

        // Update the Expense Breakdown dropdown
        updateExpenseBreakdownDropdown(data);

        // Update the Buy & Hold Projections tables
        updateBuyAndHoldProjectionsTables(data);

        // Update the Down Payment Scenarios table
        updateDownPaymentScenariosTable(data);

        // Update the DSCR Loan Qualification table
        updateDSCRLoanQualificationTable(data);

        // Update the Detailed Property Analysis section
        updateDetailedPropertyAnalysis(data);
    }

    // Function to update the Expense Breakdown dropdown
    function updateExpenseBreakdownDropdown(data) {
        if (!data || !data.calculations || !data.calculations.expense_breakdown) {
            console.warn('Cannot update Expense Breakdown dropdown: missing data');
            return;
        }

        console.log('Updating Expense Breakdown dropdown with new data');

        const expenseBreakdown = data.calculations.expense_breakdown;

        // Find the dropdown content
        let dropdownContent = null;
        const dropdownToggles = document.querySelectorAll('.dropdown-toggle');
        for (const toggle of dropdownToggles) {
            if (toggle.textContent.includes('Expense Breakdown')) {
                dropdownContent = toggle.nextElementSibling;
                break;
            }
        }

        if (!dropdownContent) {
            console.warn('Cannot find expense breakdown dropdown content');
            return;
        }

        // Update the expense values using a more compatible approach
        const propertyDetails = dropdownContent.querySelectorAll('.property-detail');
        propertyDetails.forEach(detail => {
            const strongElement = detail.querySelector('strong');
            if (!strongElement) return;

            const strongText = strongElement.textContent.trim();
            let span;

            if (strongText === 'Mortgage Payment') {
                span = detail.querySelector('span');
                if (span && expenseBreakdown.mortgage_payment !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.mortgage_payment).toFixed(2);
                }
            } else if (strongText === 'Vacancy Reserve') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.vacancy_reserve !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.vacancy_reserve).toFixed(2);
                }
            } else if (strongText === 'Maintenance') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.maintenance !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.maintenance).toFixed(2);
                }
            } else if (strongText === 'Property Taxes') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.property_taxes !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.property_taxes).toFixed(2);
                }
            } else if (strongText === 'Insurance') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.insurance !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.insurance).toFixed(2);
                }
            } else if (strongText === 'CapEx Reserve') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.capex_reserve !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.capex_reserve).toFixed(2);
                }
            } else if (strongText === 'Property Management') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.property_management !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.property_management).toFixed(2);
                }
            } else if (strongText === 'Utilities') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.utilities !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.utilities).toFixed(2);
                }
            } else if (strongText === 'HOA Fees') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.hoa_fees !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.hoa_fees).toFixed(2);
                }
            } else if (strongText === 'Landscaping') {
                span = detail.querySelector('.editable-field span');
                if (span && expenseBreakdown.landscaping !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.landscaping).toFixed(2);
                }
            } else if (strongText === 'Total Monthly Expenses') {
                span = detail.querySelector('span');
                if (span && expenseBreakdown.total_expenses !== undefined) {
                    span.textContent = '$' + parseFloat(expenseBreakdown.total_expenses).toFixed(2);
                }
            }
        });

        // Update the expense breakdown chart
        if (window.expenseChartInstance && expenseBreakdown) {
            const values = [
                parseFloat(expenseBreakdown.mortgage_payment || 0),
                parseFloat(expenseBreakdown.vacancy_reserve || 0),
                parseFloat(expenseBreakdown.maintenance || 0),
                parseFloat(expenseBreakdown.property_taxes || 0),
                parseFloat(expenseBreakdown.insurance || 0),
                parseFloat(expenseBreakdown.capex_reserve || 0),
                parseFloat(expenseBreakdown.property_management || 0),
                parseFloat(expenseBreakdown.utilities || 0),
                parseFloat(expenseBreakdown.hoa_fees || 0),
                parseFloat(expenseBreakdown.landscaping || 0)
            ];

            // Make sure the chart labels match the values
            const labels = [
                'Mortgage',
                'Vacancy',
                'Maintenance',
                'Property Taxes',
                'Insurance',
                'CapEx',
                'Property Management',
                'Utilities',
                'HOA Fees',
                'Landscaping'
            ];

            // Update both data and labels
            window.expenseChartInstance.data.datasets[0].data = values;
            window.expenseChartInstance.data.labels = labels;
            window.expenseChartInstance.update();
            console.log('Expense breakdown chart updated successfully with all expense categories');
        }
    }

    // Function to update the Buy & Hold Projections tables
    function updateBuyAndHoldProjectionsTables(data) {
        if (!data || !data.calculations || !data.calculations.future_projections) {
            console.warn('Cannot update Buy & Hold Projections tables: missing data');
            return;
        }

        console.log('Updating Buy & Hold Projections tables with new data');

        // Find the Buy & Hold Projections card
        const h3Elements = document.querySelectorAll('.card h3');
        let buyHoldH3 = null;
        for (const h3 of h3Elements) {
            if (h3.textContent.includes('Buy & Hold Projections')) {
                buyHoldH3 = h3;
                break;
            }
        }

        if (!buyHoldH3) {
            console.warn('Buy & Hold Projections card not found');
            return;
        }

        const cardElement = buyHoldH3.closest('.card');
        if (!cardElement) {
            console.warn('Buy & Hold Projections card element not found');
            return;
        }

        // Update the description paragraph
        const descriptionParagraph = cardElement.querySelector('p');
        if (descriptionParagraph) {
            descriptionParagraph.textContent = `Long-term investment projections based on ${data.calculations.future_projections.property_appreciation_rate}% annual property appreciation and ${data.calculations.future_projections.rent_growth_rate}% annual rent growth.`;
        }

        // Get all tables in the card
        const tables = cardElement.querySelectorAll('.data-table');
        if (!tables || tables.length === 0) {
            console.warn('No tables found in Buy & Hold Projections card');
            return;
        }

        // Update each table
        tables.forEach((table, tableIndex) => {
            const tableBody = table.querySelector('tbody');
            if (!tableBody) {
                console.warn(`Table body not found in table ${tableIndex}`);
                return;
            }

            const rows = tableBody.querySelectorAll('tr');
            if (!rows || rows.length === 0) {
                console.warn(`No rows found in table ${tableIndex}`);
                return;
            }

            // Update each row in the table
            rows.forEach(row => {
                const firstCell = row.querySelector('td:first-child');
                if (!firstCell) return;

                const rowTitle = firstCell.textContent.trim();
                const fp = data.calculations.future_projections;

                // Skip rows that don't need updating (like static percentage rows)
                if (rowTitle === 'Vacancy Rate:' || 
                    rowTitle === 'Income Increase:' || 
                    rowTitle === 'Expense Increase:' || 
                    rowTitle === 'Appreciation:') {
                    return;
                }

                // Get all value cells in the row (skip the first cell which is the title)
                const valueCells = row.querySelectorAll('td:not(:first-child)');
                if (!valueCells || valueCells.length === 0) return;

                // Define the years we're interested in
                const years = [1, 2, 3, 5, 10, 20, 30];

                // Update each cell based on the row title and year
                valueCells.forEach((cell, cellIndex) => {
                    if (cellIndex >= years.length) return;

                    const year = years[cellIndex];
                    let value = null;
                    let prefix = '';
                    let isNegative = false;

                    // Determine which value to use based on the row title
                    switch (rowTitle) {
                        case 'Gross Rent:':
                            value = fp.rent_values[year] * 12;
                            break;
                        case 'Vacancy:':
                            value = fp.vacancy_values[year] * 12;
                            prefix = '- ';
                            break;
                        case 'Operating Income:':
                            value = fp.operating_income_values[year] * 12;
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Property Taxes:':
                            value = fp.property_taxes_values[year] * 12;
                            break;
                        case 'Insurance:':
                            value = fp.insurance_values[year] * 12;
                            prefix = '+';
                            break;
                        case 'Property Management:':
                            value = fp.property_management_values[year] * 12;
                            prefix = '+';
                            break;
                        case 'Maintenance:':
                            value = fp.maintenance_values[year] * 12;
                            prefix = '+';
                            break;
                        case 'Capital Reserves:':
                            value = fp.capital_reserves_values[year] * 12;
                            prefix = '+';
                            break;
                        case 'Operating Expenses:':
                            value = fp.operating_expenses_values[year] * 12;
                            prefix = '= ';
                            break;
                        case 'Net Operating Income:':
                            value = fp.net_operating_income_values[year] * 12;
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Loan Payments:':
                            value = fp.loan_payments_values[year];
                            prefix = '-';
                            break;
                        case 'Cash Flow:':
                            value = fp.cash_flow_values[year];
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Loan Interest:':
                            value = fp.loan_interest_values[year];
                            prefix = '+';
                            break;
                        case 'Depreciation:':
                            value = fp.depreciation_values[year];
                            prefix = '+';
                            break;
                        case 'Total Deductions:':
                            value = fp.total_deductions_values[year];
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Property Value:':
                            value = fp.property_values[year];
                            break;
                        case 'Loan Balance:':
                            value = fp.loan_balances[year];
                            prefix = '- ';
                            break;
                        case 'LTV Ratio:':
                            value = fp.ltv_ratio_values[year];
                            // This is a percentage, so we'll handle it differently
                            if (value !== null) {
                                cell.textContent = `${value.toFixed(1)}%`;
                                return;
                            }
                            break;
                        case 'Total Equity:':
                            value = fp.total_equity_values[year];
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Equity:':
                            value = fp.total_equity_values[year];
                            break;
                        case 'Selling Costs (3%):':
                            value = fp.selling_costs_values[year];
                            prefix = '-';
                            break;
                        case 'Sale Proceeds:':
                            value = fp.sale_proceeds_values[year];
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Cumulative Cash Flow:':
                            value = fp.cumulative_cash_flow_values[year];
                            prefix = '+';
                            isNegative = value < 0;
                            break;
                        case 'Total Cash Invested:':
                            value = fp.total_cash_invested;
                            prefix = '-';
                            break;
                        case 'Total Profit:':
                            value = fp.total_profit_values[year];
                            prefix = '=';
                            isNegative = value < 0;
                            break;
                        case 'Cap Rate (Purchase Price):':
                        case 'Cap Rate (Market Value):':
                        case 'Cash on Cash Return:':
                        case 'Return on Equity:':
                        case 'Return on Investment:':
                        case 'Internal Rate of Return:':
                        case 'Rent to Value:':
                        case 'Debt Yield:':
                            // These are percentages
                            const percentageField = rowTitle.toLowerCase().replace(/[^a-z0-9]/g, '_') + '_values';
                            if (fp[percentageField] && fp[percentageField][year] !== undefined) {
                                value = fp[percentageField][year];
                                isNegative = value < 0;
                                cell.innerHTML = `<span class="${isNegative ? 'negative' : 'positive'}">${value.toFixed(1)}%</span>`;
                                return;
                            }
                            break;
                        case 'Gross Rent Multiplier:':
                        case 'Equity Multiple:':
                        case 'Break Even Ratio:':
                        case 'Debt Coverage Ratio:':
                            // These are ratios
                            const ratioField = rowTitle.toLowerCase().replace(/[^a-z0-9]/g, '_') + '_values';
                            if (fp[ratioField] && fp[ratioField][year] !== undefined) {
                                value = fp[ratioField][year];
                                isNegative = value < 0;
                                cell.innerHTML = `<span class="${isNegative ? 'negative' : 'positive'}">${value.toFixed(2)}</span>`;
                                return;
                            }
                            break;
                        default:
                            // For any other row, try to find a matching field in the future_projections object
                            const fieldName = rowTitle.toLowerCase().replace(/[^a-z0-9]/g, '_') + '_values';
                            if (fp[fieldName] && fp[fieldName][year] !== undefined) {
                                value = fp[fieldName][year];
                            }
                            break;
                    }

                    // Update the cell content if we found a value
                    if (value !== null) {
                        // Check if the cell has a span element (for colored values)
                        const span = cell.querySelector('span');
                        if (span) {
                            // Update the span content and class
                            span.textContent = `$${Math.round(value).toLocaleString()}`;
                            if (isNegative) {
                                span.classList.add('negative');
                                span.classList.remove('positive');
                            } else {
                                span.classList.add('positive');
                                span.classList.remove('negative');
                            }

                            // Make sure the prefix is preserved
                            // Get the current cell content
                            const cellText = cell.childNodes[0];
                            // If the first node is a text node and doesn't include the prefix
                            if (cellText && cellText.nodeType === Node.TEXT_NODE && !cellText.nodeValue.includes(prefix)) {
                                // Set the text node value to the prefix
                                cellText.nodeValue = prefix;
                            } else if (!cellText || cellText.nodeType !== Node.TEXT_NODE) {
                                // If there's no text node before the span, add one with the prefix
                                cell.insertBefore(document.createTextNode(prefix), span);
                            }
                        } else {
                            // Update the cell content directly
                            cell.textContent = `${prefix}$${Math.round(value).toLocaleString()}`;
                        }
                    }
                });
            });
        });

        console.log('Buy & Hold Projections tables updated successfully');
    }

    // Function to update the Detailed Property Analysis section
    function updateDetailedPropertyAnalysis(data) {
        if (!data || !data.calculations) return;

        // Update Monthly Cash Flow
        const monthlyCashFlow = document.querySelector('#detailed-analysis-tab .property-details .property-detail:nth-child(1) span');
        if (monthlyCashFlow && data.calculations.final_estimated_rent && data.calculations.estimated_monthly_expenses) {
            const profit = parseFloat(data.calculations.final_estimated_rent) - parseFloat(data.calculations.estimated_monthly_expenses);
            monthlyCashFlow.textContent = '$' + profit.toFixed(2) + ' per month';

            // Update the class based on the profit
            if (profit > 0) {
                monthlyCashFlow.classList.add('positive');
                monthlyCashFlow.classList.remove('negative', 'neutral');
            } else if (profit < 0) {
                monthlyCashFlow.classList.add('negative');
                monthlyCashFlow.classList.remove('positive', 'neutral');
            } else {
                monthlyCashFlow.classList.add('neutral');
                monthlyCashFlow.classList.remove('positive', 'negative');
            }
        }

        // Update Annual Cash Flow
        const annualCashFlow = document.querySelector('#detailed-analysis-tab .property-details .property-detail:nth-child(2) span');
        if (annualCashFlow && data.calculations.final_estimated_rent && data.calculations.estimated_monthly_expenses) {
            const annualProfit = (parseFloat(data.calculations.final_estimated_rent) - parseFloat(data.calculations.estimated_monthly_expenses)) * 12;
            annualCashFlow.textContent = '$' + annualProfit.toFixed(2);

            // Update the class based on the profit
            if (annualProfit > 0) {
                annualCashFlow.classList.add('positive');
                annualCashFlow.classList.remove('negative', 'neutral');
            } else if (annualProfit < 0) {
                annualCashFlow.classList.add('negative');
                annualCashFlow.classList.remove('positive', 'neutral');
            } else {
                annualCashFlow.classList.add('neutral');
                annualCashFlow.classList.remove('positive', 'negative');
            }
        }

        // Update DSCR Ratio
        const dscrRatio = document.querySelector('#detailed-analysis-tab .property-details .property-detail:nth-child(3) span');
        if (dscrRatio && data.calculations.dscr_ratio) {
            dscrRatio.textContent = parseFloat(data.calculations.dscr_ratio).toFixed(2);

            // Update the class based on the DSCR ratio
            if (parseFloat(data.calculations.dscr_ratio) >= 1.25) {
                dscrRatio.classList.add('positive');
                dscrRatio.classList.remove('negative', 'neutral');
            } else if (parseFloat(data.calculations.dscr_ratio) >= 1) {
                dscrRatio.classList.add('neutral');
                dscrRatio.classList.remove('positive', 'negative');
            } else {
                dscrRatio.classList.add('negative');
                dscrRatio.classList.remove('positive', 'neutral');
            }
        }

        // Update Risk Level
        const riskLevel = document.querySelector('#detailed-analysis-tab .property-details .property-detail:nth-child(4) span');
        if (riskLevel && data.calculations.investment_metrics && data.calculations.investment_metrics.risk_level) {
            riskLevel.textContent = data.calculations.investment_metrics.risk_level;

            // Update the class based on the risk level
            if (data.calculations.investment_metrics.risk_level === 'Low') {
                riskLevel.classList.add('positive');
                riskLevel.classList.remove('negative', 'neutral');
            } else if (data.calculations.investment_metrics.risk_level === 'Medium') {
                riskLevel.classList.add('neutral');
                riskLevel.classList.remove('positive', 'negative');
            } else {
                riskLevel.classList.add('negative');
                riskLevel.classList.remove('positive', 'neutral');
            }
        }

        // Update Recommended Price for 5% Cap Rate
        // Use the calculateRecommendedPrice function to ensure consistent calculation and display
        // First update window.propertyData with the new values
        if (data.calculations) {
            if (!window.propertyData) {
                window.propertyData = {};
            }

            if (data.calculations.final_estimated_rent) {
                window.propertyData.final_estimated_rent = data.calculations.final_estimated_rent;
            }

            if (data.calculations.expense_breakdown) {
                window.propertyData.expense_breakdown = data.calculations.expense_breakdown;
            }

            // Call the functions to calculate and display the recommended prices
            calculateRecommendedPrice();
            calculateRecommendedPriceCashOnCash();
        }

        // Update Cash Return by Down Payment metrics
        const cashReturnMetrics = document.querySelectorAll('#detailed-analysis-tab .financial-metrics .metric');
        if (cashReturnMetrics.length > 0 && data.calculations.cash_return_per_year) {
            const downPayments = ['0.1', '0.15', '0.2', '0.25'];
            cashReturnMetrics.forEach((metric, index) => {
                if (index < downPayments.length) {
                    const dp = downPayments[index];
                    const metricValue = metric.querySelector('.metric-value');
                    if (metricValue && data.calculations.cash_return_per_year[dp] !== undefined) {
                        metricValue.textContent = parseFloat(data.calculations.cash_return_per_year[dp]).toFixed(2) + '%';

                        // Update the class based on the cash return
                        if (parseFloat(data.calculations.cash_return_per_year[dp]) > 5) {
                            metric.classList.add('positive');
                            metric.classList.remove('negative', 'neutral');
                        } else if (parseFloat(data.calculations.cash_return_per_year[dp]) < 0) {
                            metric.classList.add('negative');
                            metric.classList.remove('positive', 'neutral');
                        } else {
                            metric.classList.add('neutral');
                            metric.classList.remove('positive', 'negative');
                        }
                    }
                }
            });
        }
    }

    // Function to update the Down Payment Scenarios table
    function updateDownPaymentScenariosTable(data) {
        if (!data || !data.calculations || !data.calculations.mortgage_data) return;

        // Find the Mortgage & Return Analysis card
        const h3Elements = document.querySelectorAll('.card h3');
        let mortgageH3 = null;
        for (const h3 of h3Elements) {
            if (h3.textContent.includes('Mortgage & Return Analysis')) {
                mortgageH3 = h3;
                break;
            }
        }
        if (!mortgageH3) return;

        const cardElement = mortgageH3.closest('.card');
        if (!cardElement) return;

        const tableElement = cardElement.querySelector('.data-table');
        if (!tableElement) return;

        const downPaymentScenarios = [0.1, 0.15, 0.2, 0.25, 0.3];
        downPaymentScenarios.forEach(dp => {
            const dpStr = dp.toString();
            const dpPercent = Math.round(dp * 100) + '%';

            // Find the row with the matching down payment percentage
            const rows = tableElement.querySelectorAll('tbody tr');
            let row = null;
            for (const r of rows) {
                const firstCell = r.querySelector('td:first-child');
                if (firstCell && firstCell.textContent.trim() === dpPercent) {
                    row = r;
                    break;
                }
            }
            if (!row) return;

            const mortgageData = data.calculations.mortgage_data[dpStr];
            if (!mortgageData) return;

            const cells = row.querySelectorAll('td');
            if (cells.length >= 6) {
                cells[1].textContent = '$' + parseFloat(mortgageData.down_payment_amount).toFixed(2);
                cells[2].textContent = '$' + parseFloat(mortgageData.monthly_payment).toFixed(2);
                cells[3].textContent = '$' + parseFloat(mortgageData.gross_profit).toFixed(2);
                cells[4].textContent = '$' + parseFloat(mortgageData.annual_cash_flow).toFixed(2);
                cells[5].textContent = parseFloat(mortgageData.cash_return).toFixed(2) + '%';
            }

            // Update the row class based on the gross profit
            if (parseFloat(mortgageData.gross_profit) > 0) {
                row.classList.add('positive-row');
                row.classList.remove('negative-row');
            } else {
                row.classList.add('negative-row');
                row.classList.remove('positive-row');
            }
        });
    }

    // Function to update the DSCR Loan Qualification table
    function updateDSCRLoanQualificationTable(data) {
        if (!data || !data.calculations || !data.calculations.investment_metrics || !data.calculations.mortgage_data) return;

        // Find the DSCR Loan Qualification card
        const h3Elements = document.querySelectorAll('.card h3');
        let dscrH3 = null;
        for (const h3 of h3Elements) {
            if (h3.textContent.includes('DSCR Loan Qualification')) {
                dscrH3 = h3;
                break;
            }
        }
        if (!dscrH3) return;

        const cardElement = dscrH3.closest('.card');
        if (!cardElement) return;

        const tableElement = cardElement.querySelector('.data-table');
        if (!tableElement) return;

        const dpsToUpdate = ['0.15', '0.2', '0.25'];
        dpsToUpdate.forEach(dp => {
            const dpPercent = Math.round(parseFloat(dp) * 100) + '%';
            // Find the row with the matching down payment percentage
            const rows = tableElement.querySelectorAll('tbody tr');
            let row = null;
            for (const r of rows) {
                const firstCell = r.querySelector('td:first-child');
                if (firstCell && firstCell.textContent.trim() === dpPercent) {
                    row = r;
                    break;
                }
            }
            if (!row) return;

            const dscr_ratio = data.calculations.investment_metrics.dscr_values[dp];
            const monthly_expenses = data.calculations.investment_metrics.dscr_expenses[dp];
            const qualifies = data.calculations.investment_metrics.dscr_qualifies[dp];

            const cells = row.querySelectorAll('td');
            if (cells.length >= 5) {
                cells[1].textContent = '$' + parseFloat(data.calculations.mortgage_data[dp].monthly_payment).toFixed(2);
                cells[2].textContent = '$' + parseFloat(monthly_expenses).toFixed(2);
                cells[3].textContent = parseFloat(dscr_ratio).toFixed(2);
                cells[4].textContent = qualifies ? 'Qualifies' : 'Does Not Qualify';
            }

            // Update the row class based on whether it qualifies
            if (qualifies) {
                row.classList.add('positive-row');
                row.classList.remove('negative-row');
            } else {
                row.classList.add('negative-row');
                row.classList.remove('positive-row');
            }
        });
    }
    // Tab functionality
    const tabs = document.querySelectorAll('.tab:not(.mini-tabs .tab)');
    const tabContents = document.querySelectorAll('.tab-content');

    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            // Remove active class from all tabs
            tabs.forEach(t => t.classList.remove('active'));
            // Add active class to clicked tab
            this.classList.add('active');

            // Hide all tab content
            tabContents.forEach(content => content.classList.remove('active'));
            // Show content for clicked tab
            document.getElementById(this.dataset.tab + '-tab').classList.add('active');
        });
    });

    // Mini-tabs functionality
    const miniTabs = document.querySelectorAll('.mini-tabs .tab');
    const miniTabContents = document.querySelectorAll('.mini-tabs + .tab-content, .mini-tabs + .tab-content + .tab-content');

    miniTabs.forEach(tab => {
        tab.addEventListener('click', function() {
            // Remove active class from all mini-tabs
            miniTabs.forEach(t => t.classList.remove('active'));
            // Add active class to clicked mini-tab
            this.classList.add('active');

            // Hide all mini-tab content
            miniTabContents.forEach(content => content.classList.remove('active'));
            // Show content for clicked mini-tab
            document.getElementById(this.dataset.tab + '-tab').classList.add('active');
        });
    });

    // Dropdown functionality
    const dropdownToggles = document.querySelectorAll('.dropdown-toggle');

    dropdownToggles.forEach(toggle => {
        toggle.addEventListener('click', function() {
            this.classList.toggle('active');
            const dropdownContent = this.nextElementSibling;
            if (dropdownContent.classList.contains('show')) {
                dropdownContent.classList.remove('show');
            } else {
                dropdownContent.classList.add('show');
            }
        });
    });

    // Enhanced search page functionality
    const form = document.getElementById('analysis-form');
    const loadingIndicator = document.getElementById('loading');
    const analyzeButton = document.getElementById('analyze-btn');
    const addressInput = document.getElementById('address-input');
    const clearButton = document.getElementById('clear-btn');
    const exampleAddresses = document.querySelectorAll('.example-address');

    // Function to show loading animation
    function showLoading() {
        if (loadingIndicator) {
            loadingIndicator.style.display = 'block';

            // Add dynamic loading messages
            const loadingStatus = document.querySelector('.loading-status');
            if (loadingStatus) {
                const loadingMessages = [
                    'Analyzing property data...',
                    'Fetching comparable properties...',
                    'Calculating investment metrics...',
                    'Generating financial projections...',
                    'Almost there...'
                ];

                let messageIndex = 0;
                const messageInterval = setInterval(() => {
                    if (messageIndex < loadingMessages.length) {
                        loadingStatus.textContent = loadingMessages[messageIndex];
                        messageIndex++;
                    } else {
                        clearInterval(messageInterval);
                    }
                }, 5000);
            }
        }

        // Disable the analyze button
        if (analyzeButton) {
            analyzeButton.disabled = true;
            analyzeButton.classList.add('disabled');
            analyzeButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
        }
    }

    // Clear input field functionality
    if (clearButton && addressInput) {
        clearButton.addEventListener('click', function() {
            addressInput.value = '';
            addressInput.focus();
        });
    }

    // Example address click functionality
    if (exampleAddresses && addressInput) {
        exampleAddresses.forEach(example => {
            example.addEventListener('click', function() {
                addressInput.value = this.textContent;
                addressInput.focus();

                // Animate the input field to indicate it's been filled
                addressInput.classList.add('highlight-input');
                setTimeout(() => {
                    addressInput.classList.remove('highlight-input');
                }, 1000);
            });
        });
    }

    // Add floating animation to feature cards on scroll
    const featureCards = document.querySelectorAll('.feature-card');
    if (featureCards.length > 0) {
        window.addEventListener('scroll', function() {
            const scrollPosition = window.scrollY;
            featureCards.forEach((card, index) => {
                // Add a slight delay between each card
                setTimeout(() => {
                    if (scrollPosition > 100) {
                        card.classList.add('float');
                    } else {
                        card.classList.remove('float');
                    }
                }, index * 150);
            });
        });
    }

    // Add input animation
    if (addressInput) {
        addressInput.addEventListener('focus', function() {
            this.parentElement.classList.add('input-focused');
        });

        addressInput.addEventListener('blur', function() {
            this.parentElement.classList.remove('input-focused');
        });

        // Add auto-complete animation
        addressInput.addEventListener('input', function() {
            if (this.value.length > 0) {
                clearButton.style.display = 'block';
            } else {
                clearButton.style.display = 'none';
            }
        });
    }

    // Form submission handling
    if (form) {
        form.addEventListener('submit', function(e) {
            // Validate input
            if (addressInput && addressInput.value.trim() === '') {
                e.preventDefault();
                addressInput.classList.add('error');

                // Shake animation for error
                addressInput.classList.add('shake');
                setTimeout(() => {
                    addressInput.classList.remove('shake');
                }, 500);

                return false;
            }

            // Clear localStorage to ensure the search uses calculated values from the logic
            console.log('Clearing localStorage for new search');
            localStorage.removeItem('updatedPropertyData');
            window.lastUpdatedData = null;

            // Show loading animation
            showLoading();
        });
    }

    // Add parallax effect to hero section
    const heroSection = document.querySelector('.hero-section');
    if (heroSection) {
        window.addEventListener('scroll', function() {
            const scrollPosition = window.scrollY;
            heroSection.style.backgroundPositionY = scrollPosition * 0.5 + 'px';
        });
    }

    // Add typing animation to hero title
    const heroTitle = document.querySelector('.hero-title');
    if (heroTitle && !document.querySelector('.results-container')) {
        // Only run this on the search page, not the results page
        setTimeout(() => {
            heroTitle.classList.add('animated');
        }, 500);
    }

    // Initialize charts if they exist
    initializeCharts();

    // Calculate and display the recommended prices
    calculateRecommendedPrice();
    calculateRecommendedPriceCashOnCash();

    // Initialize the rent gap scale if we're on the results page and propertyData exists
    if (document.querySelector('.results-container') && window.propertyData) {
        updateRentGapScale({calculations: window.propertyData});
    }

    // Initialize editable fields
    initializeEditableFields();

    // Add click functionality to metrics to show calculation details
    const metrics = document.querySelectorAll('.metric');
    metrics.forEach(metric => {
        metric.addEventListener('click', function() {
            const details = this.querySelector('.calculation-details');
            if (details) {
                // Close any other open calculation details
                document.querySelectorAll('.calculation-details').forEach(detail => {
                    if (detail !== details && detail.style.display === 'block') {
                        detail.style.display = 'none';
                    }
                });

                // Toggle this calculation details
                if (details.style.display === 'none' || details.style.display === '') {
                    details.style.display = 'block';
                } else {
                    details.style.display = 'none';
                }
            }
        });
    });

    // Format numbers with commas for thousands
    function formatNumber(number) {
        if (number === null || number === undefined || isNaN(number)) {
            return '0';
        }
        return number.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    }

    // Format currency values
    function formatCurrency(amount) {
        if (amount === null || amount === undefined || isNaN(amount)) {
            return '$0.00';
        }
        return '$' + formatNumber(parseFloat(amount).toFixed(2));
    }

    // Format percentage values
    function formatPercentage(value) {
        if (value === null || value === undefined || isNaN(value)) {
            return '0.00%';
        }
        return parseFloat(value).toFixed(2) + '%';
    }

    // Function to calculate and display the recommended price for desired ROI
    function calculateRecommendedPrice(customRoiPercentage = null) {
        // Check if we're on the results page and if propertyData exists
        if (!document.querySelector('.results-container') || !window.propertyData) {
            return;
        }

        // Get the ROI percentage from the input field or use the provided value
        let roiPercentage;
        if (customRoiPercentage !== null) {
            roiPercentage = customRoiPercentage;
        } else {
            const roiInput = document.getElementById('roi-percentage-input');
            roiPercentage = roiInput ? parseFloat(roiInput.value) : 7.5;
        }

        console.log(`Calculating recommended price for ${roiPercentage}% ROI`);

        const recommendedPrice = document.getElementById('recommended-price-roi');
        if (!recommendedPrice) {
            console.warn('Could not find recommended price element');
            return;
        }

        // Check if we have the necessary data
        if (window.propertyData.final_estimated_rent && 
            window.propertyData.expense_breakdown && 
            window.propertyData.expense_breakdown.operating_expenses) {

            // Calculate annual cash flow = Annual Rent - Annual Operating Expenses (excluding mortgage)
            const annualRent = parseFloat(window.propertyData.final_estimated_rent) * 12;
            const annualOperatingExpenses = parseFloat(window.propertyData.expense_breakdown.operating_expenses) * 12;
            const annualCashFlow = annualRent - annualOperatingExpenses;

            // Calculate recommended purchase price for desired ROI
            // ROI = Annual Cash Flow / Purchase Price * 100
            // roiPercentage = Annual Cash Flow / Recommended Price * 100
            // Recommended Price = Annual Cash Flow / (roiPercentage / 100)
            const recommendedPriceValue = annualCashFlow / (roiPercentage / 100);

            // Update the element with the calculated value
            recommendedPrice.textContent = '$' + recommendedPriceValue.toLocaleString(undefined, {maximumFractionDigits: 0});

            // Add calculation details that will be shown when clicked
            const propertyDetail = recommendedPrice.closest('.property-detail');
            if (propertyDetail) {
                // Check if calculation details already exist
                let detailsElement = propertyDetail.querySelector('.calculation-details');

                // Create or update calculation details
                if (!detailsElement) {
                    // Create calculation details element
                    detailsElement = document.createElement('div');
                    detailsElement.className = 'calculation-details';
                    detailsElement.style.display = 'none';

                    // Append to property detail
                    propertyDetail.appendChild(detailsElement);

                    // Add click event listener to toggle calculation details
                    propertyDetail.addEventListener('click', function(event) {
                        // Don't toggle if clicking on the input or button
                        if (event.target.id === 'roi-percentage-input' || event.target.id === 'update-roi-btn') {
                            return;
                        }

                        if (detailsElement.style.display === 'none' || detailsElement.style.display === '') {
                            // Close any other open calculation details
                            document.querySelectorAll('.calculation-details').forEach(detail => {
                                if (detail !== detailsElement && detail.style.display === 'block') {
                                    detail.style.display = 'none';
                                }
                            });

                            detailsElement.style.display = 'block';
                        } else {
                            detailsElement.style.display = 'none';
                        }
                    });
                }

                // Update the calculation details content
                detailsElement.innerHTML = `
                    <p><strong>Calculation:</strong></p>
                    <p>Annual Rent: $${annualRent.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>Annual Operating Expenses: $${annualOperatingExpenses.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>Annual Cash Flow: $${annualCashFlow.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>Desired ROI: ${roiPercentage}%</p>
                    <p>Recommended Price = Annual Cash Flow / (ROI / 100) = $${annualCashFlow.toLocaleString(undefined, {maximumFractionDigits: 2})} / (${roiPercentage} / 100) = $${recommendedPriceValue.toLocaleString(undefined, {maximumFractionDigits: 0})}</p>
                `;
            }
        } else {
            console.warn('Missing data for recommended price calculation');
            recommendedPrice.textContent = 'Data unavailable';
        }
    }

    // Function to calculate and display the recommended price for desired Cash on Cash Return
    function calculateRecommendedPriceCashOnCash(customCocPercentage = null) {
        // Check if we're on the results page and if propertyData exists
        if (!document.querySelector('.results-container') || !window.propertyData) {
            return;
        }

        // Get the Cash on Cash percentage from the input field or use the provided value
        let cocPercentage;
        if (customCocPercentage !== null) {
            cocPercentage = customCocPercentage;
        } else {
            const cocInput = document.getElementById('coc-percentage-input');
            cocPercentage = cocInput ? parseFloat(cocInput.value) : 7.5;
        }

        // Get the closing costs percentage from the input field
        const closingCostsInput = document.getElementById('closing-costs-percentage');
        const closingCostPercentage = closingCostsInput ? parseFloat(closingCostsInput.value) / 100 : 0.025;

        // Get the upfront repairs/renovations amount from the input field
        const upfrontRepairsInput = document.getElementById('upfront-repairs');
        const upfrontRepairs = upfrontRepairsInput ? parseFloat(upfrontRepairsInput.value) : 0;

        // Get the other initial costs amount from the input field
        const otherCostsInput = document.getElementById('other-costs');
        const otherCosts = otherCostsInput ? parseFloat(otherCostsInput.value) : 0;

        console.log(`Calculating recommended price for ${cocPercentage}% Cash on Cash Return`);
        console.log(`Closing Costs: ${(closingCostPercentage * 100).toFixed(1)}%, Upfront Repairs: $${upfrontRepairs}, Other Costs: $${otherCosts}`);

        const recommendedPrice = document.getElementById('recommended-price-coc');
        if (!recommendedPrice) {
            console.warn('Could not find recommended price element for Cash on Cash');
            return;
        }

        // Check if we have the necessary data
        if (window.propertyData.final_estimated_rent && 
            window.propertyData.expense_breakdown && 
            window.propertyData.expense_breakdown.operating_expenses) {

            // Step 1: Calculate Annual Pre-Tax Cash Flow
            // Annual Pre-Tax Cash Flow = Gross Rental Income - Operating Expenses - Debt Service
            const annualRent = parseFloat(window.propertyData.final_estimated_rent) * 12; // Gross Rental Income
            const annualOperatingExpenses = parseFloat(window.propertyData.expense_breakdown.operating_expenses) * 12; // Operating Expenses without mortgage
            const annualDebtService = parseFloat(window.propertyData.expense_breakdown.mortgage_payment) * 12; // Annual Debt Service (mortgage payment)

            // Annual Cash Flow = Annual Rent - Annual Operating Expenses - Annual Debt Service
            const annualCashFlow = annualRent - annualOperatingExpenses - annualDebtService;

            // For Cash on Cash Return, we need to consider the down payment percentage
            const downPaymentPercentage = 0.20; // 20% down payment

            // Step 2: Calculate Total Cash Invested
            // Total Cash Invested = Down Payment + Closing Costs + Upfront Repairs/Renovations + Other initial costs
            // For a given purchase price P:
            // Down Payment = P * downPaymentPercentage
            // Closing Costs = P * closingCostPercentage
            // Total Cash Invested = P * downPaymentPercentage + P * closingCostPercentage + upfrontRepairs + otherCosts
            //                     = P * (downPaymentPercentage + closingCostPercentage) + upfrontRepairs + otherCosts

            // Step 3: Calculate Recommended Purchase Price
            // For the desired Cash on Cash Return, we need to calculate the expected annual cash flow
            // Cash on Cash Return = (Annual Cash Flow / Total Cash Invested) * 100
            // Expected Annual Cash Flow = (Cash on Cash Return / 100) * Total Cash Invested

            // Calculate the actual purchase price and total cash invested
            const actualPurchasePrice = window.propertyData.list_price;
            const downPayment = actualPurchasePrice * downPaymentPercentage;
            const closingCosts = actualPurchasePrice * closingCostPercentage;
            const totalCashInvested = downPayment + closingCosts + upfrontRepairs + otherCosts;

            // Calculate the expected annual cash flow for the desired Cash on Cash Return
            const expectedAnnualCashFlow = (cocPercentage / 100) * totalCashInvested;

            // Now we need to calculate the recommended purchase price that would yield this expected annual cash flow
            // We know that:
            // Annual Cash Flow = Annual Rent - Annual Operating Expenses - Annual Debt Service
            // We need to solve for the purchase price that would result in a debt service that gives us the expected annual cash flow

            // First, calculate what the annual debt service should be to achieve the expected annual cash flow
            const targetAnnualDebtService = annualRent - annualOperatingExpenses - expectedAnnualCashFlow;

            // Now, calculate the loan amount that would result in this annual debt service
            // We know that the annual debt service is 12 times the monthly mortgage payment
            // And the monthly mortgage payment is calculated based on the loan amount, interest rate, and loan term
            // For simplicity, we'll use a standard formula to estimate the loan amount

            // Assuming a 30-year loan at 8% interest rate
            const annualInterestRate = 0.08;
            const loanTermYears = 30;
            const monthlyInterestRate = annualInterestRate / 12;
            const numberOfPayments = loanTermYears * 12;

            // Calculate the loan amount that would result in the target annual debt service
            // Using the formula: Loan Amount = Monthly Payment * ((1 - (1 + Monthly Interest Rate)^-Number of Payments) / Monthly Interest Rate)
            const monthlyDebtService = targetAnnualDebtService / 12;
            const loanAmount = monthlyDebtService * ((1 - Math.pow(1 + monthlyInterestRate, -numberOfPayments)) / monthlyInterestRate);

            // The loan amount is (1 - downPaymentPercentage) of the purchase price
            // So, Purchase Price = Loan Amount / (1 - downPaymentPercentage)
            const recommendedPriceValue = loanAmount / (1 - downPaymentPercentage);

            // Update the element with the calculated value
            recommendedPrice.textContent = '$' + recommendedPriceValue.toLocaleString(undefined, {maximumFractionDigits: 0});

            // Add calculation details that will be shown when clicked
            const propertyDetail = recommendedPrice.closest('.property-detail');
            if (propertyDetail) {
                // Check if calculation details already exist
                let detailsElement = propertyDetail.querySelector('.calculation-details');

                // Create or update calculation details
                if (!detailsElement) {
                    // Create calculation details element
                    detailsElement = document.createElement('div');
                    detailsElement.className = 'calculation-details';
                    detailsElement.style.display = 'none';

                    // Append to property detail
                    propertyDetail.appendChild(detailsElement);

                    // Add click event listener to toggle calculation details
                    propertyDetail.addEventListener('click', function(event) {
                        // Don't toggle if clicking on the input or button
                        if (event.target.id === 'coc-percentage-input' || 
                            event.target.id === 'update-coc-btn' ||
                            event.target.id === 'closing-costs-percentage' ||
                            event.target.id === 'upfront-repairs' ||
                            event.target.id === 'other-costs') {
                            return;
                        }

                        if (detailsElement.style.display === 'none' || detailsElement.style.display === '') {
                            // Close any other open calculation details
                            document.querySelectorAll('.calculation-details').forEach(detail => {
                                if (detail !== detailsElement && detail.style.display === 'block') {
                                    detail.style.display = 'none';
                                }
                            });

                            detailsElement.style.display = 'block';
                        } else {
                            detailsElement.style.display = 'none';
                        }
                    });
                }

                // Calculate the down payment and closing costs using the actual purchase price, not the recommended price
                const actualPurchasePrice = window.propertyData.list_price;
                const downPayment = actualPurchasePrice * downPaymentPercentage;
                const closingCosts = actualPurchasePrice * closingCostPercentage;
                const totalCashInvested = downPayment + closingCosts + upfrontRepairs + otherCosts;

                // Update the calculation details content
                detailsElement.innerHTML = `
                    <p><strong>Step-by-Step Calculation:</strong></p>
                    <p>1. Annual Pre-Tax Cash Flow = Gross Rental Income - Operating Expenses - Debt Service</p>
                    <p>   Annual Rent: $${annualRent.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Annual Operating Expenses: $${annualOperatingExpenses.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Annual Debt Service: $${annualDebtService.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Annual Cash Flow: $${annualCashFlow.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>2. Total Cash Invested = Down Payment + Closing Costs + Upfront Repairs/Renovations + Other initial costs</p>
                    <p>   Down Payment: ${(downPaymentPercentage * 100).toFixed(1)}% of Actual Purchase Price ($${actualPurchasePrice.toLocaleString(undefined, {maximumFractionDigits: 2})}) = $${downPayment.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Closing Costs: ${(closingCostPercentage * 100).toFixed(1)}% of Actual Purchase Price ($${actualPurchasePrice.toLocaleString(undefined, {maximumFractionDigits: 2})}) = $${closingCosts.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Upfront Repairs/Renovations: $${upfrontRepairs.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Other Initial Costs: $${otherCosts.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Total Cash Invested: $${totalCashInvested.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>3. Cash-on-Cash Return = (Annual Cash Flow / Total Cash Invested) × 100</p>
                    <p>   Desired Cash-on-Cash Return: ${cocPercentage}%</p>
                    <p>   Expected Annual Cash Flow: $${expectedAnnualCashFlow.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>4. Calculate Target Annual Debt Service</p>
                    <p>   Target Annual Debt Service = Annual Rent - Annual Operating Expenses - Expected Annual Cash Flow</p>
                    <p>   Target Annual Debt Service = $${annualRent.toLocaleString(undefined, {maximumFractionDigits: 2})} - $${annualOperatingExpenses.toLocaleString(undefined, {maximumFractionDigits: 2})} - $${expectedAnnualCashFlow.toLocaleString(undefined, {maximumFractionDigits: 2})} = $${targetAnnualDebtService.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>5. Calculate Loan Amount</p>
                    <p>   Monthly Debt Service: $${monthlyDebtService.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>   Loan Amount: $${loanAmount.toLocaleString(undefined, {maximumFractionDigits: 2})}</p>
                    <p>6. Calculate Recommended Purchase Price</p>
                    <p>   Recommended Purchase Price = Loan Amount / (1 - Down Payment Percentage)</p>
                    <p>   Recommended Purchase Price = $${loanAmount.toLocaleString(undefined, {maximumFractionDigits: 2})} / (1 - ${downPaymentPercentage}) = $${recommendedPriceValue.toLocaleString(undefined, {maximumFractionDigits: 0})}</p>
                `;
            }
        } else {
            console.warn('Missing data for recommended price calculation');
            recommendedPrice.textContent = 'Data unavailable';
        }
    }

    // Global variables to store chart instances
    window.propertyLoanChartInstance = null;
    window.rentGrowthChartInstance = null;
    window.expenseChartInstance = null;
    window.cashReturnChartInstance = null;
    window.cashFlowOverTimeChartInstance = null;
    window.equityOverTimeChartInstance = null;

    // Initialize charts
    function initializeCharts() {
        // Check if propertyData exists
        if (!window.propertyData) {
            console.warn("Property data not available for charts");
            return;
        }

        console.log("Initializing charts with property data:", window.propertyData);
        console.log("Future projections data:", window.propertyData.future_projections);

        Chart.helpers.each(Chart.instances, function(instance) {
            instance.destroy();
        });

        // Property Value vs Loan Balance Chart
        const propertyLoanChart = document.getElementById('property-loan-chart');
        if (propertyLoanChart && window.propertyData.future_projections) {
            const data = window.propertyData.future_projections;

            // Validate data
            if (!data.years_data || !Array.isArray(data.years_data) || 
                !data.property_values || !Array.isArray(data.property_values) ||
                !data.loan_balances || !Array.isArray(data.loan_balances)) {
                console.warn("Invalid data for property loan chart");
                return;
            }

            // Ensure arrays have enough elements and values are valid numbers
            const yearsData = Array.isArray(data.years_data) ? 
                data.years_data.map(year => parseInt(year) || 0) : Array.from({length: 31}, (_, i) => i);

            const propertyValues = Array.isArray(data.property_values) ? 
                data.property_values.map(val => parseFloat(val) || 0) : Array(31).fill(0);

            const loanBalances = Array.isArray(data.loan_balances) ? 
                data.loan_balances.map(val => parseFloat(val) || 0) : Array(31).fill(0);

            // Check if all values are zero
            const allPropertyValuesZero = propertyValues.every(val => val === 0);
            const allLoanBalancesZero = loanBalances.every(val => val === 0);

            if (allPropertyValuesZero && allLoanBalancesZero) {
                console.warn("All property values and loan balances are zero, not rendering chart");
                return;
            }

            // Chart configuration
            const chartConfig = {
                type: 'line',
                data: {
                    labels: yearsData,
                    datasets: [
                        {
                            label: 'Property Value',
                            data: propertyValues,
                            borderColor: '#3498db',
                            backgroundColor: 'rgba(52, 152, 219, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        },
                        {
                            label: 'Loan Balance',
                            data: loanBalances,
                            borderColor: '#e74c3c',
                            backgroundColor: 'rgba(231, 76, 60, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Property Value vs. Loan Balance Over Time',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (context.parsed.y !== null) {
                                        label += formatCurrency(context.parsed.y);
                                    }
                                    return label;
                                }
                            }
                        },
                        legend: {
                            position: 'top',
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Years'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Amount ($)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return formatCurrency(value);
                                }
                            }
                        }
                    },
                    interaction: {
                        intersect: false,
                        mode: 'index'
                    }
                }
            };

            // Check if chart instance already exists
            if (window.propertyLoanChartInstance) {
                console.log('Updating existing property loan chart');
                console.log('Years data:', yearsData);
                console.log('Property values:', propertyValues);
                console.log('Loan balances:', loanBalances);
                console.log('Current chart data:', window.propertyLoanChartInstance.data);

                // Update chart data
                window.propertyLoanChartInstance.data.labels = yearsData;
                window.propertyLoanChartInstance.data.datasets[0].data = propertyValues;
                window.propertyLoanChartInstance.data.datasets[1].data = loanBalances;

                console.log('Updated chart data:', window.propertyLoanChartInstance.data);

                try {
                    window.propertyLoanChartInstance.update();
                    console.log('Property loan chart updated successfully');
                } catch (error) {
                    console.error('Error updating property loan chart:', error);
                }
            } else {
                console.log('Creating new property loan chart');
                console.log('Years data:', yearsData);
                console.log('Property values:', propertyValues);
                console.log('Loan balances:', loanBalances);

                try {
                    // Create new chart instance
                    window.propertyLoanChartInstance = new Chart(propertyLoanChart, chartConfig);
                    console.log('Property loan chart created successfully');
                } catch (error) {
                    console.error('Error creating property loan chart:', error);
                }
            }
        }

        // Rent Growth Chart
        const rentGrowthChart = document.getElementById('rent-growth-chart');
        if (rentGrowthChart && window.propertyData && window.propertyData.future_projections) {
            const data = window.propertyData.future_projections;

            // Validate data
            if (!data.years_data || !Array.isArray(data.years_data) || 
                !data.rent_values || !Array.isArray(data.rent_values)) {
                console.warn("Invalid data for rent growth chart");
                return;
            }

            // Ensure arrays have enough elements
            const yearsData = Array.isArray(data.years_data) && data.years_data.length >= 11 ? 
                data.years_data.slice(0, 11) : Array.from({length: 11}, (_, i) => i);

            const rentValues = Array.isArray(data.rent_values) && data.rent_values.length >= 11 ? 
                data.rent_values.slice(0, 11) : Array(11).fill(0);

            // Chart configuration
            const chartConfig = {
                type: 'line',
                data: {
                    labels: yearsData, // First 10 years
                    datasets: [
                        {
                            label: 'Monthly Rent',
                            data: rentValues,
                            borderColor: '#27ae60',
                            backgroundColor: 'rgba(39, 174, 96, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Projected Rent Growth Over 10 Years',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (context.parsed.y !== null) {
                                        label += formatCurrency(context.parsed.y);
                                    }
                                    return label;
                                }
                            }
                        },
                        legend: {
                            position: 'top',
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Years'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Monthly Rent ($)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return formatCurrency(value);
                                }
                            }
                        }
                    },
                    interaction: {
                        intersect: false,
                        mode: 'index'
                    }
                }
            };

            // Check if chart instance already exists
            if (window.rentGrowthChartInstance) {
                console.log('Updating existing rent growth chart');
                console.log('Years data:', yearsData);
                console.log('Rent values:', rentValues);
                console.log('Current chart data:', window.rentGrowthChartInstance.data);

                // Update chart data
                window.rentGrowthChartInstance.data.labels = yearsData;
                window.rentGrowthChartInstance.data.datasets[0].data = rentValues;

                console.log('Updated chart data:', window.rentGrowthChartInstance.data);

                try {
                    window.rentGrowthChartInstance.update();
                    console.log('Rent growth chart updated successfully');
                } catch (error) {
                    console.error('Error updating rent growth chart:', error);
                }
            } else {
                console.log('Creating new rent growth chart');
                console.log('Years data:', yearsData);
                console.log('Rent values:', rentValues);

                try {
                    // Create new chart instance
                    window.rentGrowthChartInstance = new Chart(rentGrowthChart, chartConfig);
                    console.log('Rent growth chart created successfully');
                } catch (error) {
                    console.error('Error creating rent growth chart:', error);
                }
            }
        }

        // Expense Breakdown Chart
        const expenseChart = document.getElementById('expense-breakdown-chart');
        if (expenseChart && window.propertyData && window.propertyData.expense_breakdown) {
            const data = window.propertyData.expense_breakdown;

            // Validate data
            if (!data) {
                console.warn("Invalid expense breakdown data");
                return;
            }

            const labels = [
                'Mortgage Payment', 
                'Vacancy Reserve', 
                'Maintenance', 
                'Property Taxes', 
                'Insurance', 
                'CapEx Reserve',
                'Property Management',
                'Utilities',
                'HOA Fees',
                'Landscaping'
            ];

            // Ensure all values exist and are numbers
            const values = [
                parseFloat(data.mortgage_payment || 0),
                parseFloat(data.vacancy_reserve || 0),
                parseFloat(data.maintenance || 0),
                parseFloat(data.property_taxes || 0),
                parseFloat(data.insurance || 0),
                parseFloat(data.capex_reserve || 0),
                parseFloat(data.property_management || 0),
                parseFloat(data.utilities || 0),
                parseFloat(data.hoa_fees || 0),
                parseFloat(data.landscaping || 0)
            ];

            // Check if all values are zero
            const allZero = values.every(val => val === 0);
            if (allZero) {
                console.warn("All expense values are zero, not rendering chart");
                return;
            }

            // Chart configuration
            const chartConfig = {
                type: 'doughnut',
                data: {
                    labels: labels,
                    datasets: [{
                        data: values,
                        backgroundColor: [
                            'rgba(52, 152, 219, 0.7)',  // Blue
                            'rgba(231, 76, 60, 0.7)',   // Red
                            'rgba(241, 196, 15, 0.7)',  // Yellow
                            'rgba(46, 204, 113, 0.7)',  // Green
                            'rgba(155, 89, 182, 0.7)',  // Purple
                            'rgba(52, 73, 94, 0.7)',    // Dark Blue/Gray
                            'rgba(243, 156, 18, 0.7)',  // Orange
                            'rgba(26, 188, 156, 0.7)',  // Teal
                            'rgba(236, 64, 122, 0.7)',  // Pink
                            'rgba(41, 128, 185, 0.7)'   // Light Blue
                        ],
                        borderColor: [
                            'rgba(52, 152, 219, 1)',    // Blue
                            'rgba(231, 76, 60, 1)',     // Red
                            'rgba(241, 196, 15, 1)',    // Yellow
                            'rgba(46, 204, 113, 1)',    // Green
                            'rgba(155, 89, 182, 1)',    // Purple
                            'rgba(52, 73, 94, 1)',      // Dark Blue/Gray
                            'rgba(243, 156, 18, 1)',    // Orange
                            'rgba(26, 188, 156, 1)',    // Teal
                            'rgba(236, 64, 122, 1)',    // Pink
                            'rgba(41, 128, 185, 1)'     // Light Blue
                        ],
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Monthly Expense Breakdown',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const label = context.label || '';
                                    const value = context.raw;
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const percentage = Math.round((value / total) * 100);
                                    return `${label}: ${formatCurrency(value)} (${percentage}%)`;
                                }
                            }
                        },
                        legend: {
                            position: 'right',
                        }
                    }
                }
            };

            // Check if chart instance already exists
            if (window.expenseChartInstance) {
                console.log('Updating existing expense breakdown chart');
                console.log('Labels:', labels);
                console.log('Values:', values);
                console.log('Current chart data:', window.expenseChartInstance.data);

                // Update chart data
                window.expenseChartInstance.data.labels = labels;
                window.expenseChartInstance.data.datasets[0].data = values;

                console.log('Updated chart data:', window.expenseChartInstance.data);

                try {
                    window.expenseChartInstance.update();
                    console.log('Expense breakdown chart updated successfully');
                } catch (error) {
                    console.error('Error updating expense breakdown chart:', error);
                }
            } else {
                console.log('Creating new expense breakdown chart');
                console.log('Labels:', labels);
                console.log('Values:', values);

                try {
                    // Create new chart instance
                    window.expenseChartInstance = new Chart(expenseChart, chartConfig);
                    console.log('Expense breakdown chart created successfully');
                } catch (error) {
                    console.error('Error creating expense breakdown chart:', error);
                }
            }
        }

        // Cash Return by Down Payment Chart
        const cashReturnChart = document.getElementById('cash-return-chart');
        if (cashReturnChart && window.propertyData && window.propertyData.cash_return_per_year) {
            const data = window.propertyData.cash_return_per_year;

            // Validate data
            if (!data || typeof data !== 'object' || Object.keys(data).length === 0) {
                console.warn("Invalid cash return data");
                return;
            }

            // Safely extract and convert values
            const labels = Object.keys(data).map(key => `${parseFloat(key) * 100}% Down`);
            const values = Object.values(data).map(val => parseFloat(val) || 0);

            // Check if all values are zero or NaN
            const allZeroOrNaN = values.every(val => val === 0 || isNaN(val));
            if (allZeroOrNaN) {
                console.warn("All cash return values are zero or NaN, not rendering chart");
                return;
            }

            // Chart configuration
            const chartConfig = {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Cash on Cash Return',
                        data: values,
                        backgroundColor: 'rgba(52, 152, 219, 0.7)',
                        borderColor: 'rgba(52, 152, 219, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Cash on Cash Return by Down Payment',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return `Return: ${formatPercentage(context.raw)}`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Down Payment Percentage'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Return (%)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return formatPercentage(value);
                                }
                            }
                        }
                    }
                }
            };

            // Check if chart instance already exists
            if (window.cashReturnChartInstance) {
                console.log('Updating existing cash return chart');
                console.log('Labels:', labels);
                console.log('Values:', values);
                console.log('Current chart data:', window.cashReturnChartInstance.data);

                // Update chart data
                window.cashReturnChartInstance.data.labels = labels;
                window.cashReturnChartInstance.data.datasets[0].data = values;

                console.log('Updated chart data:', window.cashReturnChartInstance.data);

                try {
                    window.cashReturnChartInstance.update();
                    console.log('Cash return chart updated successfully');
                } catch (error) {
                    console.error('Error updating cash return chart:', error);
                }
            } else {
                console.log('Creating new cash return chart');
                console.log('Labels:', labels);
                console.log('Values:', values);

                try {
                    // Create new chart instance
                    window.cashReturnChartInstance = new Chart(cashReturnChart, chartConfig);
                    console.log('Cash return chart created successfully');
                } catch (error) {
                    console.error('Error creating cash return chart:', error);
                }
            }
        }

        // Cash Flow Over Time Chart
        const cashFlowOverTimeChart = document.getElementById('cash-flow-over-time-chart');
        if (cashFlowOverTimeChart && window.propertyData && window.propertyData.future_projections) {
            const data = window.propertyData.future_projections;

            // Validate data
            if (!data.years_data || !Array.isArray(data.years_data) || 
                !data.cash_flow_values || !Array.isArray(data.cash_flow_values)) {
                console.warn("Invalid data for cash flow over time chart");
                return;
            }

            // Ensure arrays have enough elements and values are valid numbers
            const yearsData = Array.isArray(data.years_data) ? 
                data.years_data.map(year => parseInt(year) || 0) : Array.from({length: 31}, (_, i) => i);

            const cashFlowValues = Array.isArray(data.cash_flow_values) ? 
                data.cash_flow_values.map(val => Math.abs(parseFloat(val) || 0)) : Array(31).fill(0);

            // Check if all values are zero
            const allCashFlowValuesZero = cashFlowValues.every(val => val === 0);

            if (allCashFlowValuesZero) {
                console.warn("All cash flow values are zero, not rendering chart");
                return;
            }

            // Chart configuration
            const chartConfig = {
                type: 'line',
                data: {
                    labels: yearsData,
                    datasets: [
                        {
                            label: 'Cash Flow',
                            data: cashFlowValues,
                            borderColor: '#2ecc71',
                            backgroundColor: 'rgba(46, 204, 113, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Cash Flow Over Time',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (context.parsed.y !== null) {
                                        label += formatCurrency(context.parsed.y);
                                    }
                                    return label;
                                }
                            }
                        },
                        legend: {
                            position: 'top',
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Years'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Cash Flow ($)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return formatCurrency(value);
                                }
                            }
                        }
                    }
                }
            };

            // Check if chart instance already exists
            if (window.cashFlowOverTimeChartInstance) {
                console.log('Updating existing cash flow over time chart');

                // Update chart data
                window.cashFlowOverTimeChartInstance.data.labels = yearsData;
                window.cashFlowOverTimeChartInstance.data.datasets[0].data = cashFlowValues;

                try {
                    window.cashFlowOverTimeChartInstance.update();
                    console.log('Cash flow over time chart updated successfully');
                } catch (error) {
                    console.error('Error updating cash flow over time chart:', error);
                }
            } else {
                console.log('Creating new cash flow over time chart');

                try {
                    // Create new chart instance
                    window.cashFlowOverTimeChartInstance = new Chart(cashFlowOverTimeChart, chartConfig);
                    console.log('Cash flow over time chart created successfully');
                } catch (error) {
                    console.error('Error creating cash flow over time chart:', error);
                }
            }
        }

        // Equity Over Time Chart
        const equityOverTimeChart = document.getElementById('equity-over-time-chart');
        if (equityOverTimeChart && window.propertyData && window.propertyData.future_projections) {
            const data = window.propertyData.future_projections;

            // Validate data
            if (!data.years_data || !Array.isArray(data.years_data) || 
                !data.total_equity_values || !Array.isArray(data.total_equity_values)) {
                console.warn("Invalid data for equity over time chart");
                return;
            }

            // Ensure arrays have enough elements and values are valid numbers
            const yearsData = Array.isArray(data.years_data) ? 
                data.years_data.map(year => parseInt(year) || 0) : Array.from({length: 31}, (_, i) => i);

            const equityValues = Array.isArray(data.total_equity_values) ? 
                data.total_equity_values.map(val => parseFloat(val) || 0) : Array(31).fill(0);

            // Check if all values are zero
            const allEquityValuesZero = equityValues.every(val => val === 0);

            if (allEquityValuesZero) {
                console.warn("All equity values are zero, not rendering chart");
                return;
            }

            // Chart configuration
            const chartConfig = {
                type: 'line',
                data: {
                    labels: yearsData,
                    datasets: [
                        {
                            label: 'Total Equity',
                            data: equityValues,
                            borderColor: '#9b59b6',
                            backgroundColor: 'rgba(155, 89, 182, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Equity Over Time',
                            font: {
                                size: 16,
                                weight: 'bold'
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (context.parsed.y !== null) {
                                        label += formatCurrency(context.parsed.y);
                                    }
                                    return label;
                                }
                            }
                        },
                        legend: {
                            position: 'top',
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Years'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Equity ($)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return formatCurrency(value);
                                }
                            }
                        }
                    }
                }
            };

            // Check if chart instance already exists
            if (window.equityOverTimeChartInstance) {
                console.log('Updating existing equity over time chart');

                // Update chart data
                window.equityOverTimeChartInstance.data.labels = yearsData;
                window.equityOverTimeChartInstance.data.datasets[0].data = equityValues;

                try {
                    window.equityOverTimeChartInstance.update();
                    console.log('Equity over time chart updated successfully');
                } catch (error) {
                    console.error('Error updating equity over time chart:', error);
                }
            } else {
                console.log('Creating new equity over time chart');

                try {
                    // Create new chart instance
                    window.equityOverTimeChartInstance = new Chart(equityOverTimeChart, chartConfig);
                    console.log('Equity over time chart created successfully');
                } catch (error) {
                    console.error('Error creating equity over time chart:', error);
                }
            }
        }
    }

    window.updateDisplayedValues = updateDisplayedValues;
    window.updateMetricValues = updateMetricValues;
    window.updateCalculationDetails = updateCalculationDetails;
    window.updateRentGapAnalysis = updateRentGapAnalysis;
    window.updateOtherElements = updateOtherElements;
    window.updateExpenseBreakdownDropdown = updateExpenseBreakdownDropdown;
    window.updateBuyAndHoldProjectionsTables = updateBuyAndHoldProjectionsTables;
    window.updateDetailedPropertyAnalysis = updateDetailedPropertyAnalysis;
    window.updateDownPaymentScenariosTable = updateDownPaymentScenariosTable;
    window.updateDSCRLoanQualificationTable = updateDSCRLoanQualificationTable;
    window.initializeCharts = initializeCharts;
    window.formatNumber = formatNumber;
    window.formatCurrency = formatCurrency;
    window.formatPercentage = formatPercentage;
});

// Function to initialize editable fields - moved outside DOMContentLoaded for global access
function initializeEditableFields() {
        const estimatedRentInput = document.getElementById('estimated-rent-input');
        const updateRentBtn = document.getElementById('update-rent-btn');
        const propertyPriceInput = document.getElementById('property-price-input');
        const updatePriceBtn = document.getElementById('update-price-btn');
        const updateExpensesBtn = document.getElementById('update-expenses-btn');
        const roiPercentageInput = document.getElementById('roi-percentage-input');
        const updateRoiBtn = document.getElementById('update-roi-btn');
        const cocPercentageInput = document.getElementById('coc-percentage-input');
        const updateCocBtn = document.getElementById('update-coc-btn');

        if (estimatedRentInput && updateRentBtn) {
            updateRentBtn.addEventListener('click', function() {
                updatePropertyValues('rent', estimatedRentInput.value);
            });
        }

        if (propertyPriceInput && updatePriceBtn) {
            updatePriceBtn.addEventListener('click', function() {
                updatePropertyValues('price', propertyPriceInput.value);
            });
        }

        if (updateExpensesBtn) {
            updateExpensesBtn.addEventListener('click', function() {
                updateExpensePercentages();
            });
        }

        if (roiPercentageInput && updateRoiBtn) {
            updateRoiBtn.addEventListener('click', function() {
                const roiPercentage = parseFloat(roiPercentageInput.value);
                if (!isNaN(roiPercentage) && roiPercentage > 0) {
                    calculateRecommendedPrice(roiPercentage);
                } else {
                    alert('Please enter a valid ROI percentage greater than 0.');
                }
            });
        }

        if (cocPercentageInput && updateCocBtn) {
            updateCocBtn.addEventListener('click', function() {
                // Get and validate all input values
                const cocPercentage = parseFloat(cocPercentageInput.value);
                const closingCostsInput = document.getElementById('closing-costs-percentage');
                const closingCostPercentage = closingCostsInput ? parseFloat(closingCostsInput.value) : 2.5;
                const upfrontRepairsInput = document.getElementById('upfront-repairs');
                const upfrontRepairs = upfrontRepairsInput ? parseFloat(upfrontRepairsInput.value) : 0;
                const otherCostsInput = document.getElementById('other-costs');
                const otherCosts = otherCostsInput ? parseFloat(otherCostsInput.value) : 0;

                // Validate all inputs
                if (isNaN(cocPercentage) || cocPercentage <= 0) {
                    alert('Please enter a valid Cash on Cash percentage greater than 0.');
                    return;
                }

                if (isNaN(closingCostPercentage) || closingCostPercentage < 0) {
                    alert('Please enter a valid Closing Costs percentage (0 or greater).');
                    return;
                }

                if (isNaN(upfrontRepairs) || upfrontRepairs < 0) {
                    alert('Please enter a valid Upfront Repairs amount (0 or greater).');
                    return;
                }

                if (isNaN(otherCosts) || otherCosts < 0) {
                    alert('Please enter a valid Other Costs amount (0 or greater).');
                    return;
                }

                // All inputs are valid, calculate the recommended price
                calculateRecommendedPriceCashOnCash(cocPercentage);
            });
        }
    }

// Function to update expense percentages - moved outside DOMContentLoaded for global access
function updateExpensePercentages() {
        console.log('[EXPENSES] Starting expense update');
        
        const expenseInputs = {
            vacancy: document.getElementById('vacancy-percent-input'),
            maintenance: document.getElementById('maintenance-percent-input'),
            property_taxes: document.getElementById('property-taxes-percent-input'),
            insurance: document.getElementById('insurance-input'),
            capex: document.getElementById('capex-input'),
            property_management: document.getElementById('property-management-percent-input'),
            utilities: document.getElementById('utilities-input'),
            hoa_fees: document.getElementById('hoa-fees-input'),
            landscaping: document.getElementById('landscaping-input')
        };

        const expensePercentages = {};
        let hasInvalidInput = false;

        for (const [key, input] of Object.entries(expenseInputs)) {
            if (!input) {
                console.warn(`[EXPENSES] Input not found for ${key}`);
                continue;
            }
            
            let value = parseFloat(input.value);
            
            if (['vacancy', 'maintenance', 'property_taxes', 'property_management'].includes(key)) {
                value = value / 100;
            }
            
            if (isNaN(value)) {
                console.error(`[EXPENSES] Invalid value for ${key}: ${input.value}`);
                hasInvalidInput = true;
                break;
            }
            
            expensePercentages[key] = value;
        }

        if (hasInvalidInput) {
            alert('Please enter valid numbers for all expense fields.');
            return;
        }

        console.log('[EXPENSES] Expense percentages:', expensePercentages);

        showLoadingOverlay();

        const addressInput = document.getElementById('current-address');
        const address = addressInput ? addressInput.value : (window.propertyData ? window.propertyData.address : '');

        if (!address) {
            console.error('[EXPENSES] No address found');
            alert('Address not found. Please refresh the page and try again.');
            hideLoadingOverlay();
            return;
        }

        const currentValues = getCurrentInputValues();
        console.log('[EXPENSES] Current input values:', currentValues);

        const requestData = {
            address: address,
            update_type: 'expenses',
            expense_percentages: expensePercentages
        };

        if (currentValues.rent) {
            requestData.other_type = 'rent';
            requestData.other_value = currentValues.rent;
        }

        if (currentValues.price) {
            if (requestData.other_type) {
                requestData.other_type2 = 'price';
                requestData.other_value2 = currentValues.price;
            } else {
                requestData.other_type = 'price';
                requestData.other_value = currentValues.price;
            }
        }

        // Add CSRF token for security
        const csrfToken = getCSRFToken();
        if (csrfToken) {
            requestData.csrf_token = csrfToken;
        }

        console.log('[EXPENSES] Request data:', requestData);

        fetch('/update_property', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': csrfToken
            },
            body: JSON.stringify(requestData)
        })
        .then(response => {
            console.log('[EXPENSES] Response status:', response.status);
            if (!response.ok) {
                return response.json().then(errorData => {
                    throw new Error(errorData.error || 'Network response was not ok');
                });
            }
            return response.json();
        })
        .then(data => {
            console.log('[EXPENSES] Response data received:', data);
            
            if (data.error) {
                console.error('[EXPENSES] Server error:', data.error);
                alert('Error: ' + data.error);
                hideLoadingOverlay();
                return;
            }

            if (!data.result || !data.result.calculations) {
                console.error('[EXPENSES] Invalid response structure:', data);
                alert('Invalid response from server. Please try again.');
                hideLoadingOverlay();
                return;
            }

            console.log('[EXPENSES] Recalculation successful, updating page');
            
            clearCachedData();
            
            window.lastUpdatedData = data.result;
            console.log('[EXPENSES] Stored updated data globally');

            performCompletePageUpdate(data.result);

            hideLoadingOverlay();
            console.log('[EXPENSES] Update completed successfully');
        })
        .catch(error => {
            console.error('[EXPENSES] Error during update:', error);
            alert('An error occurred while updating the expense percentages: ' + error.message);
            hideLoadingOverlay();
        });
    }

    // Function to update property values
// Function to update property values - moved outside DOMContentLoaded for global access
function updatePropertyValues(type, value) {
        console.log(`[UPDATE] Starting update for ${type} with value: ${value}`);
        
        value = value.replace(/[^0-9.]/g, '');
        const numValue = parseFloat(value);

        if (isNaN(numValue) || numValue <= 0) {
            alert('Please enter a valid number greater than zero.');
            return;
        }

        showLoadingOverlay();

        const addressInput = document.getElementById('current-address');
        const address = addressInput ? addressInput.value : (window.propertyData ? window.propertyData.address : '');

        if (!address) {
            console.error('[UPDATE] No address found');
            alert('Address not found. Please refresh the page and try again.');
            hideLoadingOverlay();
            return;
        }

        console.log(`[UPDATE] Processing update for address: ${address}`);

        const currentValues = getCurrentInputValues();
        console.log('[UPDATE] Current input values:', currentValues);

        const requestData = {
            address: address,
            update_type: type,
            value: numValue
        };

        if (type === 'rent' && currentValues.price) {
            requestData.other_type = 'price';
            requestData.other_value = currentValues.price;
        } else if (type === 'price' && currentValues.rent) {
            requestData.other_type = 'rent';
            requestData.other_value = currentValues.rent;
        }

        // Add CSRF token for security
        const csrfToken = getCSRFToken();
        if (csrfToken) {
            requestData.csrf_token = csrfToken;
        }

        console.log('[UPDATE] Request data:', requestData);

        fetch('/update_property', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': csrfToken
            },
            body: JSON.stringify(requestData)
        })
        .then(response => {
            console.log('[UPDATE] Response status:', response.status);
            const contentType = response.headers.get('content-type');
            
            if (!response.ok) {
                if (contentType && contentType.includes('application/json')) {
                    return response.json().then(errorData => {
                        throw new Error(errorData.error || 'Network response was not ok');
                    });
                } else {
                    return response.text().then(text => {
                        console.error('[UPDATE] Non-JSON error response:', text);
                        throw new Error(`Server error: ${response.status} ${response.statusText}`);
                    });
                }
            }
            
            if (contentType && contentType.includes('application/json')) {
                return response.json();
            } else {
                console.error('[UPDATE] Non-JSON success response');
                throw new Error('Unexpected response format from server');
            }
        })
        .then(data => {
            console.log('[UPDATE] Response data received:', data);
            
            if (data.error) {
                console.error('[UPDATE] Server error:', data.error);
                alert('Error: ' + data.error);
                hideLoadingOverlay();
                return;
            }

            if (!data.result || !data.result.calculations) {
                console.error('[UPDATE] Invalid response structure:', data);
                alert('Invalid response from server. Please try again.');
                hideLoadingOverlay();
                return;
            }

            console.log('[UPDATE] Recalculation successful, updating page');
            
            clearCachedData();
            
            window.lastUpdatedData = data.result;
            console.log('[UPDATE] Stored updated data globally');

            performCompletePageUpdate(data.result);

            hideLoadingOverlay();
            console.log('[UPDATE] Update completed successfully');
        })
        .catch(error => {
            console.error('[UPDATE] Error during update:', error);
            alert('An error occurred while updating the property values: ' + error.message);
            hideLoadingOverlay();
        });
    }

function getCurrentInputValues() {
        const rentInput = document.getElementById('estimated-rent-input');
        const priceInput = document.getElementById('property-price-input');
        
        const values = {};
        
        if (rentInput) {
            const rentValue = rentInput.value.replace(/[^0-9.]/g, '');
            const rent = parseFloat(rentValue);
            if (!isNaN(rent) && rent > 0) {
                values.rent = rent;
            }
        }
        
        if (priceInput) {
            const priceValue = priceInput.value.replace(/[^0-9.]/g, '');
            const price = parseFloat(priceValue);
            if (!isNaN(price) && price > 0) {
                values.price = price;
            }
        }
        
        return values;
    }

function clearCachedData() {
        localStorage.removeItem('updatedPropertyData');
        console.log('[UPDATE] Cleared cached data');
    }

function performCompletePageUpdate(data) {
        console.log('[UPDATE] Starting complete page update');
        
        try {
            window.updateDisplayedValues(data);
            window.updateMetricValues(data);
            window.updateCalculationDetails(data);
            window.updateRentGapAnalysis(data);
            window.updateOtherElements(data);
            window.updateExpenseBreakdownDropdown(data);
            console.log('[UPDATE] Page data updated successfully');
        } catch (error) {
            console.error('[UPDATE] Error updating page data:', error);
        }
        
        try {
            forceUpdateAllCharts(data);
            console.log('[UPDATE] Charts updated successfully');
        } catch (error) {
            console.error('[UPDATE] Error updating charts:', error);
        }
        
        try {
            forceUpdateAllTables(data);
            console.log('[UPDATE] Tables updated successfully');
        } catch (error) {
            console.error('[UPDATE] Error updating tables:', error);
        }
        
        try {
            updateInputFieldValues(data);
            console.log('[UPDATE] Input fields updated successfully');
        } catch (error) {
            console.error('[UPDATE] Error updating input fields:', error);
        }
    }

function forceUpdateAllCharts(data) {
        if (!data || !data.calculations) return;
        
        window.propertyData = {
            ...window.propertyData,
            ...data
        };
        
        if (window.propertyLoanChartInstance) {
            window.propertyLoanChartInstance.destroy();
            window.propertyLoanChartInstance = null;
        }
        if (window.rentGrowthChartInstance) {
            window.rentGrowthChartInstance.destroy();
            window.rentGrowthChartInstance = null;
        }
        if (window.expenseChartInstance) {
            window.expenseChartInstance.destroy();
            window.expenseChartInstance = null;
        }
        if (window.cashFlowChartInstance) {
            window.cashFlowChartInstance.destroy();
            window.cashFlowChartInstance = null;
        }
        if (window.equityChartInstance) {
            window.equityChartInstance.destroy();
            window.equityChartInstance = null;
        }
        
        window.initializeCharts(data);
    }

function forceUpdateAllTables(data) {
        if (!data || !data.calculations) return;
        
        window.updateBuyAndHoldProjectionsTables(data);
        window.updateDownPaymentScenariosTable(data);
        window.updateDSCRLoanQualificationTable(data);
        window.updateDetailedPropertyAnalysis(data);
    }

function updateInputFieldValues(data) {
        if (!data || !data.calculations) return;
        
        console.log('[UPDATE] Skipping input field updates to preserve user values');
    }

// CSRF Token Helper Function
function getCSRFToken() {
    // Try to get CSRF token from multiple sources for maximum compatibility
    
    // Method 1: Try from meta tag (if added in template)
    const metaTag = document.querySelector('meta[name="csrf-token"]');
    if (metaTag) {
        return metaTag.getAttribute('content');
    }
    
    // Method 2: Try from form input
    const formInput = document.querySelector('input[name="csrf_token"]');
    if (formInput) {
        return formInput.value;
    }
    
    // Method 3: Try from cookie (if CSRF token is stored in cookie)
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrf_token='));
    if (cookieValue) {
        return cookieValue.split('=')[1];
    }
    
    // Method 4: Try from window global variable (if set by template)
    if (window.csrfToken) {
        return window.csrfToken;
    }
    
    console.warn('CSRF token not found. Security validation may fail.');
    return null;
}

// Function to show loading overlay - moved outside DOMContentLoaded for global access
function showLoadingOverlay() {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.innerHTML = `
        <div class="loading-spinner"></div>
        <p>Recalculating property values...</p>
    `;
    document.body.appendChild(overlay);
}

// Function to hide loading overlay - moved outside DOMContentLoaded for global access
function hideLoadingOverlay() {
    const overlay = document.querySelector('.loading-overlay');
    if (overlay) {
        overlay.remove();
    }
}

function initScrollAnimations() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, observerOptions);

    document.querySelectorAll('.fade-in-up, .fade-in-left, .fade-in-right').forEach(el => {
        observer.observe(el);
    });
}

function initLoadingStates() {
    document.querySelectorAll('.btn:not([type="submit"])').forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!this.form) {
                this.classList.add('loading');
                this.disabled = true;
                
                setTimeout(() => {
                    this.classList.remove('loading');
                    this.disabled = false;
                }, 3000);
            }
        });
    });
}

function initMicroInteractions() {
    document.querySelectorAll('.card, .metric, .feature-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-8px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = '';
        });
    });

    document.querySelectorAll('input, textarea').forEach(input => {
        input.addEventListener('focus', function() {
            this.parentElement.classList.add('focused');
        });
        
        input.addEventListener('blur', function() {
            this.parentElement.classList.remove('focused');
        });
    });
}

function updateMainImage(imageSrc) {
    const mainImage = document.getElementById('main-property-image');
    const thumbnails = document.querySelectorAll('.thumbnail-image');
    
    if (mainImage && imageSrc) {
        mainImage.style.opacity = '0.5';
        
        setTimeout(() => {
            mainImage.src = imageSrc;
            mainImage.style.opacity = '1';
        }, 150);
        
        thumbnails.forEach(thumb => {
            thumb.classList.remove('active');
            if (thumb.src === imageSrc) {
                thumb.classList.add('active');
            }
        });
    }
}

function initializeImageGallery() {
    const thumbnails = document.querySelectorAll('.thumbnail-image');
    if (thumbnails.length > 0) {
        const activeThumbnail = document.querySelector('.thumbnail-image.active');
        if (!activeThumbnail) {
            thumbnails[0].classList.add('active');
        }
    }
}

// Toggle depreciation calculation details
function toggleDepreciationDetails(element) {
    const details = element.querySelector('.calculation-details');
    const icon = element.querySelector('.toggle-icon');
    
    if (details.style.display === 'none' || details.style.display === '') {
        details.style.display = 'block';
        icon.style.transform = 'rotate(90deg)';
        element.classList.add('expanded');
    } else {
        details.style.display = 'none';
        icon.style.transform = 'rotate(0deg)';
        element.classList.remove('expanded');
    }
}

// Toggle sensitivity analysis calculation details
function toggleSensitivityDetails(element) {
    const details = element.querySelector('.calculation-details');
    const icon = element.querySelector('.toggle-icon');
    
    if (details.style.display === 'none' || details.style.display === '') {
        details.style.display = 'block';
        icon.style.transform = 'rotate(90deg)';
        element.classList.add('expanded');
    } else {
        details.style.display = 'none';
        icon.style.transform = 'rotate(0deg)';
        element.classList.remove('expanded');
    }
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = { PropertyAnalyzer };
}

// ===== ENHANCED BUY & HOLD PROJECTIONS FUNCTIONALITY =====

/**
 * Show specific projection tab and hide others
 */
function showProjectionTab(tabName) {
    // Hide all tab contents
    const tabContents = document.querySelectorAll('.projection-tab-content');
    tabContents.forEach(content => {
        content.classList.remove('active');
    });
    
    // Remove active class from all tab buttons
    const tabButtons = document.querySelectorAll('.tab-button');
    tabButtons.forEach(button => {
        button.classList.remove('active');
    });
    
    // Show selected tab content
    const selectedTab = document.getElementById(tabName);
    if (selectedTab) {
        selectedTab.classList.add('active');
    }
    
    // Add active class to clicked button
    const clickedButton = event.target;
    if (clickedButton) {
        clickedButton.classList.add('active');
    }
    
    // Trigger any charts refresh if needed
    if (tabName === 'performance-metrics') {
        refreshPerformanceCharts();
    }
}

/**
 * Initialize formula tooltips for enhanced interactivity
 */
function initializeFormulaTooltips() {
    const triggers = document.querySelectorAll('.formula-trigger');
    triggers.forEach(trigger => {
        trigger.addEventListener('mouseenter', function() {
            // Add a small delay to make tooltip feel more responsive
            setTimeout(() => {
                this.style.transform = 'scale(1.1)';
            }, 100);
        });
        
        trigger.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    });
}

/**
 * Add enhanced table row interactions
 */
function initializeTableInteractions() {
    const enhancedTables = document.querySelectorAll('.enhanced-table');
    enhancedTables.forEach(table => {
        const rows = table.querySelectorAll('tbody tr');
        rows.forEach(row => {
            row.addEventListener('click', function() {
                // Briefly highlight clicked row
                this.style.backgroundColor = '#fff3cd';
                setTimeout(() => {
                    this.style.backgroundColor = '';
                }, 500);
            });
        });
    });
}

/**
 * Refresh performance charts when switching to performance tab
 */
function refreshPerformanceCharts() {
    // This would integrate with existing chart functionality
    console.log('Refreshing performance charts...');
    
    // Trigger reflow for any charts in the performance metrics tab
    const performanceTab = document.getElementById('performance-metrics');
    if (performanceTab && window.Chart) {
        const charts = performanceTab.querySelectorAll('canvas');
        charts.forEach(canvas => {
            const chart = Chart.getChart(canvas);
            if (chart) {
                chart.resize();
            }
        });
    }
}

/**
 * Calculate and display dynamic metrics
 */
function calculateDynamicMetrics() {
    // This function would calculate additional metrics based on user interactions
    // For example, if user changes assumptions, recalculate derived metrics
    console.log('Calculating dynamic metrics...');
}

/**
 * Add smooth scrolling to section headers
 */
function initializeSmoothScrolling() {
    const sectionHeaders = document.querySelectorAll('h5[id]');
    sectionHeaders.forEach(header => {
        header.style.cursor = 'pointer';
        header.addEventListener('click', function() {
            this.scrollIntoView({ 
                behavior: 'smooth',
                block: 'start'
            });
        });
    });
}

/**
 * Initialize assumption box interactions
 */
function initializeAssumptionBoxes() {
    const assumptionBoxes = document.querySelectorAll('.assumption-box');
    assumptionBoxes.forEach(box => {
        box.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 4px 12px rgba(255, 255, 255, 0.3)';
        });
        
        box.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
    });
}

/**
 * Initialize metric cards with enhanced interactions
 */
function initializeMetricCards() {
    const metricCards = document.querySelectorAll('.metric-card');
    metricCards.forEach(card => {
        card.addEventListener('click', function() {
            // Add click animation
            this.style.transform = 'scale(0.98)';
            setTimeout(() => {
                this.style.transform = 'scale(1)';
            }, 150);
        });
    });
}

/**
 * Add keyboard navigation for tabs
 */
function initializeKeyboardNavigation() {
    document.addEventListener('keydown', function(event) {
        if (event.altKey) {
            const tabs = ['annual-summary', 'detailed-breakdown', 'sale-analysis', 'performance-metrics'];
            const currentActiveTab = document.querySelector('.projection-tab-content.active');
            
            if (currentActiveTab) {
                const currentIndex = tabs.indexOf(currentActiveTab.id);
                let nextIndex;
                
                if (event.key === 'ArrowRight') {
                    nextIndex = (currentIndex + 1) % tabs.length;
                    event.preventDefault();
                } else if (event.key === 'ArrowLeft') {
                    nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
                    event.preventDefault();
                }
                
                if (nextIndex !== undefined) {
                    // Simulate click on the appropriate tab button
                    const tabButtons = document.querySelectorAll('.tab-button');
                    if (tabButtons[nextIndex]) {
                        tabButtons[nextIndex].click();
                    }
                }
            }
        }
    });
}

/**
 * Initialize print-friendly view
 */
function initializePrintView() {
    window.addEventListener('beforeprint', function() {
        // Show all tab contents for printing
        const tabContents = document.querySelectorAll('.projection-tab-content');
        tabContents.forEach(content => {
            content.style.display = 'block';
        });
    });
    
    window.addEventListener('afterprint', function() {
        // Restore tab functionality after printing
        const tabContents = document.querySelectorAll('.projection-tab-content');
        tabContents.forEach((content, index) => {
            if (index === 0) {
                content.style.display = 'block';
            } else {
                content.style.display = 'none';
            }
        });
    });
}

/**
 * Initialize all enhanced projection features
 */
function initializeEnhancedProjections() {
    // Wait for DOM to be fully loaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            initializeProjectionFeatures();
        });
    } else {
        initializeProjectionFeatures();
    }
}

function initializeProjectionFeatures() {
    try {
        initializeFormulaTooltips();
        initializeTableInteractions();
        initializeSmoothScrolling();
        initializeAssumptionBoxes();
        initializeMetricCards();
        initializeKeyboardNavigation();
        initializePrintView();
        
        console.log('Enhanced projections initialized successfully');
    } catch (error) {
        console.error('Error initializing enhanced projections:', error);
    }
}

// Auto-initialize when script loads
initializeEnhancedProjections();
