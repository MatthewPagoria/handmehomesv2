// ResultsLayout Component - Main layout structure for property results
const ResultsLayout = ({ data }) => {
    const { createElement: h } = React;
    
    // Handle PDF export
    const handleDownloadPDF = async () => {
        try {
            // Hide loading overlay first
            document.getElementById('loading-overlay').style.display = 'none';
            
            // Generate PDF using jsPDF
            const pdf = new window.jspdf.jsPDF('p', 'mm', 'a4');
            
            // Use html2canvas to capture the content
            const element = document.getElementById('property-results-content');
            const canvas = await window.html2canvas(element, {
                scale: 2,
                logging: false,
                useCORS: true
            });
            
            const imgData = canvas.toDataURL('image/png');
            const imgWidth = 210; // A4 width in mm
            const pageHeight = 295; // A4 height in mm
            const imgHeight = (canvas.height * imgWidth) / canvas.width;
            let heightLeft = imgHeight;
            let position = 0;
            
            // Add first page
            pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight);
            heightLeft -= pageHeight;
            
            // Add additional pages if needed
            while (heightLeft >= 0) {
                position = heightLeft - imgHeight;
                pdf.addPage();
                pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight);
                heightLeft -= pageHeight;
            }
            
            // Save the PDF
            const filename = window.CalculationUtils.generatePDFFilename(data.propertyOverview.address);
            pdf.save(filename);
            
        } catch (error) {
            console.error('Error generating PDF:', error);
            alert('Error generating PDF. Please try again.');
        }
    };
    
    // Handle save property
    const handleSaveProperty = async () => {
        try {
            const response = await fetch('/api/save_property', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    address: data.propertyOverview.address,
                    property_data: window.propertyData,
                    calculations: window.calculationsData
                })
            });
            
            if (response.ok) {
                alert('Property saved successfully!');
            } else {
                alert('Error saving property. Please try again.');
            }
        } catch (error) {
            console.error('Error saving property:', error);
            alert('Error saving property. Please try again.');
        }
    };
    
    // Handle re-analyze
    const handleReAnalyze = () => {
        // Redirect back to main page with address
        window.location.href = `/?address=${encodeURIComponent(data.propertyOverview.address)}`;
    };

    return h('div', { id: 'property-results-content' },
        // Header Section
        h(window.HeaderCard, {
            propertyOverview: data.propertyOverview,
            onAnalyze: handleReAnalyze,
            onSave: handleSaveProperty,
            onDownloadPDF: handleDownloadPDF
        }),
        
        // Main 3-Column Grid
        h('div', { className: 'results-grid' },
            // Left Sidebar
            h('div', { className: 'space-y-4' },
                // Property Snapshot
                h(window.PropertySnapshotCard, { 
                    propertyOverview: data.propertyOverview 
                }),
                
                // Ownership & Agent Card (if we have the data)
                data.propertyOverview.agentName && h(window.OwnershipCard, { 
                    propertyOverview: data.propertyOverview,
                    ownership: data.ownership 
                }),
                
                // Location & Zoning Card (if we have the data)
                data.details && h(window.LocationZoningCard, { 
                    propertyOverview: data.propertyOverview,
                    details: data.details 
                })
            ),
            
            // Center Main Column
            h('div', { className: 'space-y-4' },
                // Value Analysis
                h(window.ValueAnalysisCard, { 
                    valueAnalysis: data.valueAnalysis 
                }),
                
                // Rental Market Analysis
                h(window.RentalMarketCard, { 
                    rentalAnalysis: data.rentalAnalysis 
                }),
                
                // Mortgage & Debt Profile
                h(window.MortgageDebtCard, { 
                    mortgageDebt: data.mortgageDebt 
                }),
                
                // Opportunity Summary
                h(window.OpportunityCard, { 
                    opportunitySummary: data.opportunitySummary 
                }),
                
                // Buy & Hold Projections (Full Width)
                h(window.BuyHoldProjection, { 
                    buyHoldProjections: data.buyHoldProjections 
                }),
                
                // Advanced Metrics Dashboard
                h(window.AdvancedMetricsCard, { 
                    advancedMetrics: data.advancedMetrics 
                })
            ),
            
            // Right Sidebar
            h('div', { className: 'space-y-4' },
                // Market Intelligence
                h(window.MarketIntelCard, { 
                    marketIntelligence: data.marketIntelligence 
                }),
                
                // Risk Assessment
                h(window.RiskIntelCard, { 
                    riskAssessment: data.riskAssessment 
                }),
                
                // AI Insights (if available)
                data.aiInsights && h(window.AIInsightsCard, { 
                    aiInsights: data.aiInsights 
                })
            )
        )
    );
};

// Export
window.ResultsLayout = ResultsLayout; 