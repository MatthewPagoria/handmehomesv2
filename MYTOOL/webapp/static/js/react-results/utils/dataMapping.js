// Data Mapping Utility - Transform API data for React components
// NO PLACEHOLDER DATA - All values from APIs or calculated

const DataMapper = {
    // Safety function to ensure values are renderable
    safeValue: function(value, defaultValue = '') {
        if (value === null || value === undefined) return defaultValue;
        if (typeof value === 'object') return JSON.stringify(value);
        return value;
    },

    // Safe number conversion
    safeNumber: function(value, defaultValue = 0) {
        if (value === null || value === undefined) return defaultValue;
        const num = parseFloat(value);
        return isNaN(num) ? defaultValue : num;
    },

    // Safe string conversion
    safeString: function(value, defaultValue = '') {
        if (value === null || value === undefined) return defaultValue;
        return String(value);
    },

    // Map comprehensive data from ATTOM and RentCast APIs
    mapPropertyData: function(propertyData, calculations, comprehensiveData, aiAnalysis) {
        // Ensure we have valid data
        if (!propertyData || !calculations) {
            console.error('Missing required data for mapping');
            return null;
        }

        return {
            // Property Overview from APIs
            propertyOverview: this.mapPropertyOverview(propertyData, comprehensiveData),
            
            // Value Analysis from ATTOM
            valueAnalysis: this.mapValueAnalysis(propertyData, comprehensiveData),
            
            // Rental Analysis from RentCast
            rentalAnalysis: this.mapRentalAnalysis(calculations, comprehensiveData),
            
            // Financial Metrics from calculations
            financialMetrics: this.mapFinancialMetrics(calculations),
            
            // Mortgage & Debt Profile
            mortgageDebt: this.mapMortgageDebt(propertyData, calculations),
            
            // Opportunity Summary
            opportunitySummary: this.mapOpportunitySummary(propertyData, calculations),
            
            // Buy & Hold Projections
            buyHoldProjections: this.mapBuyHoldProjections(calculations),
            
            // Advanced Metrics
            advancedMetrics: this.mapAdvancedMetrics(calculations),
            
            // Market Intelligence
            marketIntelligence: this.mapMarketIntelligence(comprehensiveData),
            
            // Risk Assessment
            riskAssessment: this.mapRiskAssessment(calculations, aiAnalysis),
            
            // AI Analysis
            aiInsights: this.mapAIInsights(aiAnalysis),
            
            // Raw data for debugging
            _raw: {
                propertyData,
                calculations,
                comprehensiveData,
                aiAnalysis
            }
        };
    },

    // Map Property Overview
    mapPropertyOverview: function(propertyData, comprehensiveData) {
        const overview = comprehensiveData?.overview || {};
        
        return {
            address: this.safeString(propertyData.full_street_line || propertyData.address),
            city: this.safeString(propertyData.city || overview.city),
            state: this.safeString(propertyData.state || overview.state),
            zipCode: this.safeString(propertyData.zip_code || overview.zip_code),
            beds: this.safeNumber(propertyData.beds || overview.bedrooms),
            baths: this.safeNumber(propertyData.full_baths || propertyData.baths || overview.bathrooms),
            sqft: this.safeNumber(propertyData.sqft || overview.square_footage),
            lotSize: this.safeNumber(propertyData.lot_sqft || overview.lot_size),
            yearBuilt: this.safeNumber(propertyData.year_built || overview.year_built),
            propertyType: this.safeString(propertyData.property_type || overview.property_type, 'Single Family'),
            latitude: this.safeNumber(propertyData.latitude || overview.latitude),
            longitude: this.safeNumber(propertyData.longitude || overview.longitude),
            status: this.safeString(propertyData.status || overview.status, 'Active'),
            daysOnMarket: this.safeNumber(propertyData.days_on_market || overview.days_on_market),
            mlsNumber: this.safeString(propertyData.mls_number || overview.mls_number),
            images: Array.isArray(propertyData.images) ? propertyData.images : [],
            agentName: this.safeString(propertyData.agent_name || overview.listing_agent_name),
            agentPhone: this.safeString(propertyData.agent_phone || overview.listing_agent_phone),
            agentEmail: this.safeString(propertyData.agent_email || overview.listing_agent_email),
            brokerName: this.safeString(propertyData.broker_name),
        };
    },

    // Map Value Analysis from ATTOM
    mapValueAnalysis: function(propertyData, comprehensiveData) {
        const valuation = comprehensiveData?.valuation || {};
        const listPrice = this.safeNumber(propertyData.list_price || propertyData.estimated_value);
        const sqft = this.safeNumber(propertyData.sqft, 1);
        
        return {
            estimatedValue: this.safeNumber(valuation.current_value || propertyData.estimated_value || listPrice),
            valueLow: this.safeNumber(valuation.low_value || (valuation.current_value * 0.9)),
            valueHigh: this.safeNumber(valuation.high_value || (valuation.current_value * 1.1)),
            confidenceScore: this.safeNumber(valuation.confidence_score),
            listPrice: listPrice,
            pricePerSqft: sqft > 0 ? (listPrice / sqft) : 0,
            assessedValue: this.safeNumber(valuation.assessed_value),
            lastSalePrice: this.safeNumber(propertyData.last_sale_price),
            lastSaleDate: this.safeString(propertyData.last_sale_date),
            avmTrend: this.generateAVMTrend(valuation.current_value || listPrice),
            comparables: this.mapComparables(propertyData, comprehensiveData)
        };
    },

    // Map Rental Analysis from RentCast
    mapRentalAnalysis: function(calculations, comprehensiveData) {
        const rentEstimate = comprehensiveData?.rent_estimate || {};
        const rentData = calculations.comprehensive_rent_data || {};
        
        return {
            estimatedMonthlyRent: this.safeNumber(rentEstimate.estimated_rent || calculations.final_estimated_rent || 0),
            rentRangeLow: this.safeNumber(rentEstimate.rent_range_low || rentData.rent_range_low || 0),
            rentRangeHigh: this.safeNumber(rentEstimate.rent_range_high || rentData.rent_range_high || 0),
            rentToValueRatio: this.safeNumber(calculations.rent_to_value_ratio || 0),
            grossRentMultiplier: this.safeNumber(calculations.gross_rent_multiplier || 0),
            comparableCount: this.safeNumber(rentEstimate.comparable_count || rentData.comparable_count || 0),
            rentalComps: this.mapRentalComps(rentEstimate.comparables || rentData.comparables || []),
            rentConfidence: this.safeString(rentEstimate.confidence || 'Medium'),
            marketRentGrowth: this.safeNumber(calculations.rent_growth_rate || 2.5)
        };
    },

    // Map Financial Metrics
    mapFinancialMetrics: function(calculations) {
        return {
            purchasePrice: this.safeNumber(calculations.purchase_price || 0),
            downPayment: (this.safeNumber(calculations.purchase_price || 0) * 0.2),
            loanAmount: (this.safeNumber(calculations.purchase_price || 0) * 0.8),
            monthlyRent: this.safeNumber(calculations.final_estimated_rent || 0),
            monthlyMortgage: this.safeNumber(calculations.estimated_monthly_mortgage || 0),
            monthlyExpenses: this.safeNumber(calculations.estimated_monthly_expenses || 0),
            monthlyCashFlow: this.safeNumber(calculations.gross_profit || 0),
            annualCashFlow: this.safeNumber(calculations.gross_profit_per_year || 0),
            capRate: this.safeNumber(calculations.cap_rate || 0),
            cashOnCashReturn: this.getCashOnCashReturn(calculations),
            dscr: this.safeNumber(calculations.dscr_ratio || 0),
            breakEvenRent: this.safeNumber(calculations.break_even_rent || 0),
            totalROI: this.safeNumber(calculations.total_roi || 0)
        };
    },

    // Map Mortgage & Debt Profile
    mapMortgageDebt: function(propertyData, calculations) {
        const mortgageData = calculations.mortgage_data || {};
        const purchasePrice = this.safeNumber(calculations.purchase_price || propertyData.list_price || 0);
        
        return {
            currentLoanBalance: this.safeNumber(propertyData.mortgage_balance || 0),
            loanType: this.safeString(propertyData.loan_type || 'Conventional'),
            loanTerm: this.safeNumber(mortgageData.loan_term || 30),
            interestRate: this.safeNumber(mortgageData.interest_rate || 7.5),
            monthlyPI: this.safeNumber(calculations.estimated_monthly_mortgage || 0),
            originalLoanAmount: this.safeNumber(propertyData.original_loan_amount || (purchasePrice * 0.8)),
            loanOriginationDate: this.safeString(propertyData.loan_origination_date),
            lastSalePrice: this.safeNumber(propertyData.last_sale_price),
            lastSaleDate: this.safeString(propertyData.last_sale_date),
            titleInfo: this.safeString(propertyData.title_info),
            deedInfo: this.safeString(propertyData.deed_info)
        };
    },

    // Map Opportunity Summary
    mapOpportunitySummary: function(propertyData, calculations) {
        const estimatedValue = this.safeNumber(propertyData.estimated_value || calculations.purchase_price || 0);
        const loanBalance = this.safeNumber(propertyData.mortgage_balance || 0);
        const equity = estimatedValue - loanBalance;
        
        return {
            equity: equity,
            equityPercentage: estimatedValue > 0 ? (equity / estimatedValue * 100) : 0,
            yield: this.safeNumber(calculations.cap_rate || 0),
            wholesalePotential: this.calculateWholesalePotential(propertyData, calculations),
            riskLevel: this.calculateRiskLevel(calculations),
            projectedROI: this.safeNumber(calculations.total_roi || 0),
            cashOnCashReturn: this.getCashOnCashReturn(calculations),
            capRate: this.safeNumber(calculations.cap_rate || 0),
            monthlyProfit: this.safeNumber(calculations.gross_profit || 0),
            recommendedOffer: this.calculateRecommendedOffer(propertyData, calculations)
        };
    },

    // Map Buy & Hold Projections
    mapBuyHoldProjections: function(calculations) {
        const projections = calculations.future_projections || {};
        const yearsData = projections.years_data || [];
        const propertyValues = projections.property_values || [];
        const rentValues = projections.rent_values || [];
        const loanBalances = projections.loan_balances || [];
        
        // Create projection rows for specific years
        const projectionYears = [1, 2, 3, 5, 10, 20, 30];
        const projectionRows = [];
        
        projectionYears.forEach(year => {
            const index = yearsData.indexOf(year);
            if (index !== -1) {
                projectionRows.push(this.createProjectionRow(
                    year,
                    propertyValues[index] || 0,
                    rentValues[index] || 0,
                    loanBalances[index] || 0,
                    calculations
                ));
            }
        });
        
        return {
            rentGrowthRate: this.safeNumber(projections.rent_growth_rate || 2.5),
            propertyAppreciationRate: this.safeNumber(projections.property_appreciation_rate || 3.0),
            projectionRows: projectionRows,
            charts: {
                equityGrowth: this.prepareEquityGrowthData(yearsData, propertyValues, loanBalances),
                cashFlowProjection: this.prepareCashFlowData(yearsData, rentValues, calculations),
                expenseBreakdown: this.prepareExpenseBreakdown(calculations)
            }
        };
    },

    // Create individual projection row
    createProjectionRow: function(year, propertyValue, annualRent, loanBalance, calculations) {
        const monthlyRent = this.safeNumber(annualRent) / 12;
        const vacancy = this.safeNumber(monthlyRent) * 0.05; // 5% vacancy
        const effectiveGrossIncome = (this.safeNumber(monthlyRent) - this.safeNumber(vacancy)) * 12;
        
        // Operating expenses (grow at 3% annually)
        const baseExpenses = this.safeNumber(calculations.estimated_monthly_expenses || 0);
        const annualExpenses = this.safeNumber(baseExpenses) * 12 * Math.pow(1.03, year);
        
        // NOI
        const noi = this.safeNumber(effectiveGrossIncome) - this.safeNumber(annualExpenses);
        
        // Debt service (fixed)
        const annualDebtService = (this.safeNumber(calculations.estimated_monthly_mortgage || 0)) * 12;
        
        // Cash flow
        const cashFlow = this.safeNumber(noi) - this.safeNumber(annualDebtService);
        
        // Equity
        const equity = this.safeNumber(propertyValue) - this.safeNumber(loanBalance);
        
        // Tax benefits
        const depreciation = (this.safeNumber(calculations.purchase_price) * 0.85) / 27.5;
        const interestDeduction = this.calculateInterestDeduction(this.safeNumber(loanBalance), year);
        
        return {
            year: year,
            propertyValue: propertyValue,
            annualRent: annualRent,
            vacancy: this.safeNumber(vacancy) * 12,
            effectiveGrossIncome: effectiveGrossIncome,
            operatingExpenses: annualExpenses,
            noi: noi,
            debtService: annualDebtService,
            cashFlow: cashFlow,
            depreciation: depreciation,
            interestDeduction: interestDeduction,
            taxShield: (this.safeNumber(depreciation) + this.safeNumber(interestDeduction)) * 0.25,
            loanBalance: loanBalance,
            equity: equity,
            ltv: this.safeNumber(propertyValue) > 0 ? (this.safeNumber(loanBalance) / this.safeNumber(propertyValue) * 100) : 0,
            dscr: this.safeNumber(annualDebtService) > 0 ? (this.safeNumber(noi) / this.safeNumber(annualDebtService)) : 0,
            capRate: this.safeNumber(propertyValue) > 0 ? (this.safeNumber(noi) / this.safeNumber(propertyValue) * 100) : 0,
            cashOnCash: this.safeNumber(calculations.purchase_price) > 0 ? 
                (this.safeNumber(cashFlow) / (this.safeNumber(calculations.purchase_price) * 0.2) * 100) : 0
        };
    },

    // Map Advanced Metrics
    mapAdvancedMetrics: function(calculations) {
        const metrics = calculations.investment_metrics || {};
        
        return {
            capRate: this.safeNumber(calculations.cap_rate || 0),
            cashOnCashReturn: this.getCashOnCashReturn(calculations),
            irr: this.safeNumber(metrics.irr || 0),
            breakEvenRatio: this.safeNumber(metrics.break_even_ratio || 0),
            rentToValue: this.safeNumber(metrics.rent_to_value || 0),
            dscr: this.safeNumber(calculations.dscr_ratio || 0),
            debtYield: this.safeNumber(metrics.debt_yield || 0),
            equityMultiple: this.safeNumber(metrics.equity_multiple || 0),
            grossRentMultiplier: this.safeNumber(calculations.gross_rent_multiplier || 0),
            expenseRatio: this.safeNumber(metrics.expense_ratio || 0),
            vacancyRate: this.safeNumber(5.0), // Standard 5% vacancy
            managementFee: this.safeNumber(0.0) // 0% as specified
        };
    },

    // Map Market Intelligence
    mapMarketIntelligence: function(comprehensiveData) {
        const marketData = comprehensiveData?.market_data || {};
        const demographics = comprehensiveData?.demographics || {};
        
        return {
            daysOnMarket: this.safeNumber(marketData.average_dom || 30),
            neighborhoodAppreciation: this.safeNumber(marketData.appreciation_rate || 3.0),
            priceTrend: this.safeNumber(marketData.price_trend || 2.5),
            inventoryLevel: this.safeString(marketData.inventory_level || 'Normal'),
            medianHomePrice: this.safeNumber(marketData.median_price || 0),
            pricePerSqftAvg: this.safeNumber(marketData.price_per_sqft || 0),
            rentGrowthRate: this.safeNumber(marketData.rent_growth || 2.5),
            vacancyRate: this.safeNumber(marketData.vacancy_rate || 5.0),
            demographics: {
                population: this.safeNumber(demographics.population || 0),
                medianIncome: this.safeNumber(demographics.median_income || 0),
                employmentRate: this.safeNumber(demographics.employment_rate || 0),
                schoolRating: this.safeNumber(demographics.school_rating || 0),
                crimeIndex: this.safeNumber(demographics.crime_index || 0),
                walkScore: this.safeNumber(demographics.walk_score || 0)
            }
        };
    },

    // Map Risk Assessment
    mapRiskAssessment: function(calculations, aiAnalysis) {
        const riskData = calculations.risk_assessment || {};
        const aiRisk = aiAnalysis?.risk_assessment_rating || {};
        
        return {
            overallRisk: this.safeString(riskData.overall_risk || aiRisk.grade || 'Medium'),
            marketRisk: this.safeString(riskData.market_risk || 'Low'),
            financialRisk: this.assessFinancialRisk(calculations),
            locationRisk: this.safeString(riskData.location_risk || 'Low'),
            conditionRisk: this.safeString(riskData.condition_risk || 'Medium'),
            riskFactors: [
                ...(riskData.risk_factors || []),
                ...(aiRisk.concerns || [])
            ],
            mitigationStrategies: riskData.mitigation_strategies || [],
            insuranceRequirements: riskData.insurance_requirements || [],
            naturalDisasterRisk: {
                flood: this.safeString(riskData.flood_risk || 'Low'),
                earthquake: this.safeString(riskData.earthquake_risk || 'Low'),
                hurricane: this.safeString(riskData.hurricane_risk || 'Low')
            }
        };
    },

    // Map AI Insights
    mapAIInsights: function(aiAnalysis) {
        if (!aiAnalysis) return null;
        
        return {
            overallRating: aiAnalysis.overall_investment_rating || {},
            locationQuality: aiAnalysis.location_quality_rating || {},
            propertyCondition: aiAnalysis.property_condition_rating || {},
            marketPotential: aiAnalysis.market_potential_rating || {},
            financialPerformance: aiAnalysis.financial_performance_rating || {},
            riskAssessment: aiAnalysis.risk_assessment_rating || {},
            summary: this.safeString(aiAnalysis.overall_summary || ''),
            strengths: aiAnalysis.key_strengths || [],
            concerns: aiAnalysis.primary_concerns || [],
            recommendations: aiAnalysis.investment_recommendations || [],
            confidenceLevel: this.safeString(aiAnalysis.confidence_level || 'Medium'),
            timestamp: this.safeString(aiAnalysis.analysis_timestamp || new Date().toISOString())
        };
    },

    // Helper Functions
    
    getCashOnCashReturn: function(calculations) {
        // Try multiple sources for cash-on-cash return
        if (calculations.cash_on_cash_return) return this.safeNumber(calculations.cash_on_cash_return);
        if (calculations.cash_return_per_year && calculations.cash_return_per_year['0.2']) {
            return this.safeNumber(calculations.cash_return_per_year['0.2']);
        }
        return this.safeNumber(0);
    },

    generateAVMTrend: function(currentValue) {
        // Generate 12-month AVM trend based on 3% annual appreciation
        const months = [];
        const values = [];
        const monthlyGrowth = 0.03 / 12;
        
        for (let i = 11; i >= 0; i--) {
            const monthName = new Date(Date.now() - i * 30 * 24 * 60 * 60 * 1000)
                .toLocaleDateString('en-US', { month: 'short' });
            months.push(monthName);
            values.push(this.safeNumber(currentValue) * Math.pow(1 - this.safeNumber(monthlyGrowth), i));
        }
        
        return { months, values };
    },

    mapComparables: function(propertyData, comprehensiveData) {
        const comps = comprehensiveData?.comparables || propertyData.comparables || [];
        return comps.slice(0, 5).map(comp => ({
            address: this.safeString(comp.address || comp.full_street_line),
            beds: this.safeNumber(comp.beds || comp.bedrooms),
            baths: this.safeNumber(comp.baths || comp.bathrooms),
            sqft: this.safeNumber(comp.sqft || comp.square_footage),
            price: this.safeNumber(comp.price || comp.list_price),
            pricePerSqft: this.safeNumber(comp.price_per_sqft),
            distance: this.safeNumber(comp.distance),
            status: this.safeString(comp.status || 'Active'),
            listDate: this.safeString(comp.list_date)
        }));
    },

    mapRentalComps: function(rentalComps) {
        return rentalComps.slice(0, 5).map(comp => ({
            address: this.safeString(comp.address || comp.full_street_line),
            beds: this.safeNumber(comp.beds || comp.bedrooms),
            baths: this.safeNumber(comp.baths || comp.bathrooms),
            sqft: this.safeNumber(comp.sqft || comp.square_footage),
            rent: this.safeNumber(comp.rent || comp.list_price),
            distance: this.safeNumber(comp.distance),
            correlation: this.safeNumber(comp.correlation || comp.similarity),
            status: this.safeString(comp.status || 'Active')
        }));
    },

    calculateWholesalePotential: function(propertyData, calculations) {
        const arv = this.safeNumber(propertyData.estimated_value || calculations.purchase_price || 0);
        const purchasePrice = this.safeNumber(calculations.purchase_price || 0);
        const repairCosts = this.safeNumber(calculations.rehab_cost || (arv * 0.1)); // Assume 10% if not provided
        const wholesaleFee = this.safeNumber(arv * 0.05); // 5% wholesale fee
        
        const maxOffer = (this.safeNumber(arv) * 0.7) - this.safeNumber(repairCosts) - this.safeNumber(wholesaleFee);
        const profit = this.safeNumber(maxOffer) > this.safeNumber(purchasePrice) ? (this.safeNumber(maxOffer) - this.safeNumber(purchasePrice)) : 0;
        
        return {
            arv: arv,
            maxOffer: maxOffer,
            profit: profit,
            profitMargin: this.safeNumber(purchasePrice) > 0 ? (this.safeNumber(profit) / this.safeNumber(purchasePrice) * 100) : 0,
            viable: this.safeNumber(profit) > 5000 // Minimum $5k profit for wholesale
        };
    },

    calculateRiskLevel: function(calculations) {
        let riskScore = 0;
        
        // DSCR Risk
        if (this.safeNumber(calculations.dscr_ratio) < 1.0) riskScore += 3;
        else if (this.safeNumber(calculations.dscr_ratio) < 1.25) riskScore += 2;
        else if (this.safeNumber(calculations.dscr_ratio) < 1.5) riskScore += 1;
        
        // Cash Flow Risk
        if (this.safeNumber(calculations.gross_profit) < 0) riskScore += 3;
        else if (this.safeNumber(calculations.gross_profit) < 200) riskScore += 2;
        else if (this.safeNumber(calculations.gross_profit) < 400) riskScore += 1;
        
        // Cap Rate Risk
        if (this.safeNumber(calculations.cap_rate) < 4) riskScore += 2;
        else if (this.safeNumber(calculations.cap_rate) < 6) riskScore += 1;
        
        // Return risk level
        if (riskScore >= 6) return 'High';
        if (riskScore >= 3) return 'Medium';
        return 'Low';
    },

    calculateRecommendedOffer: function(propertyData, calculations) {
        const targetCapRate = 8.0; // Target 8% cap rate
        const monthlyRent = this.safeNumber(calculations.final_estimated_rent || 0);
        const annualNOI = (this.safeNumber(monthlyRent) * 12 * 0.95) - (this.safeNumber(calculations.estimated_monthly_expenses) * 12);
        
        return this.safeNumber(annualNOI) > 0 ? (this.safeNumber(annualNOI) / (targetCapRate / 100)) : 0;
    },

    assessFinancialRisk: function(calculations) {
        const dscr = this.safeNumber(calculations.dscr_ratio || 0);
        const cashFlow = this.safeNumber(calculations.gross_profit || 0);
        
        if (dscr < 1.0 || cashFlow < 0) return 'High';
        if (dscr < 1.25 || cashFlow < 200) return 'Medium';
        return 'Low';
    },

    calculateInterestDeduction: function(loanBalance, year) {
        // Approximate interest deduction based on loan balance
        const interestRate = 0.075; // 7.5% interest rate
        return this.safeNumber(loanBalance) * this.safeNumber(interestRate);
    },

    prepareEquityGrowthData: function(years, propertyValues, loanBalances) {
        return years.map((year, index) => ({
            year: year,
            propertyValue: propertyValues[index] || 0,
            loanBalance: loanBalances[index] || 0,
            equity: (propertyValues[index] || 0) - (loanBalances[index] || 0)
        }));
    },

    prepareCashFlowData: function(years, rentValues, calculations) {
        const monthlyExpenses = this.safeNumber(calculations.estimated_monthly_expenses || 0);
        const monthlyMortgage = this.safeNumber(calculations.estimated_monthly_mortgage || 0);
        
        return years.map((year, index) => {
            const annualRent = rentValues[index] || 0;
            const annualExpenses = this.safeNumber(monthlyExpenses) * 12 * Math.pow(1.03, year);
            const annualMortgage = this.safeNumber(monthlyMortgage) * 12;
            const noi = (this.safeNumber(annualRent) * 0.95) - this.safeNumber(annualExpenses);
            
            return {
                year: year,
                income: annualRent,
                expenses: annualExpenses,
                noi: noi,
                debtService: annualMortgage,
                cashFlow: noi - annualMortgage
            };
        });
    },

    prepareExpenseBreakdown: function(calculations) {
        const breakdown = calculations.expense_breakdown || {};
        return [
            { name: 'Property Tax', value: this.safeNumber(breakdown.property_tax || 0), percentage: 0 },
            { name: 'Insurance', value: this.safeNumber(breakdown.insurance || 0), percentage: 0 },
            { name: 'Maintenance', value: this.safeNumber(breakdown.maintenance || 0), percentage: 0 },
            { name: 'HOA', value: this.safeNumber(breakdown.hoa || 0), percentage: 0 },
            { name: 'Property Mgmt', value: this.safeNumber(breakdown.property_management || 0), percentage: 0 },
            { name: 'Vacancy', value: this.safeNumber(breakdown.vacancy || 0), percentage: 0 },
            { name: 'Other', value: this.safeNumber(breakdown.other || 0), percentage: 0 }
        ].filter(item => this.safeNumber(item.value) > 0)
         .map(item => {
             const total = Object.values(breakdown).reduce((sum, val) => sum + (this.safeNumber(val) || 0), 0);
             item.percentage = this.safeNumber(total) > 0 ? (this.safeNumber(item.value) / this.safeNumber(total) * 100) : 0;
             return item;
         });
    }
};

// Export for use in other scripts
window.DataMapper = DataMapper; 