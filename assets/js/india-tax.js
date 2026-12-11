/*
 * India personal income tax engine (individuals, resident).
 * Rules for FY 2025-26 and Tax Year 2026-27 (Budget 2026 left slabs, the
 * standard deduction and the rebate unchanged).
 * Used by calculators/tax/income-tax-calculator.html and salary-calculator.html.
 */
(function (global) {
    'use strict';

    var RULES = {
        label: 'FY 2025-26 & Tax Year 2026-27',
        cessRate: 0.04,
        new: {
            standardDeduction: 75000,
            slabs: [
                { min: 0, max: 400000, rate: 0 },
                { min: 400000, max: 800000, rate: 5 },
                { min: 800000, max: 1200000, rate: 10 },
                { min: 1200000, max: 1600000, rate: 15 },
                { min: 1600000, max: 2000000, rate: 20 },
                { min: 2000000, max: 2400000, rate: 25 },
                { min: 2400000, max: Infinity, rate: 30 }
            ],
            rebateLimit: 1200000,   // taxable income up to this pays no tax
            rebateMax: 60000,
            surchargeCap: 0.25      // new regime caps surcharge at 25%
        },
        old: {
            standardDeduction: 50000,
            slabsByAge: {
                below60: [
                    { min: 0, max: 250000, rate: 0 },
                    { min: 250000, max: 500000, rate: 5 },
                    { min: 500000, max: 1000000, rate: 20 },
                    { min: 1000000, max: Infinity, rate: 30 }
                ],
                '60to80': [
                    { min: 0, max: 300000, rate: 0 },
                    { min: 300000, max: 500000, rate: 5 },
                    { min: 500000, max: 1000000, rate: 20 },
                    { min: 1000000, max: Infinity, rate: 30 }
                ],
                above80: [
                    { min: 0, max: 500000, rate: 0 },
                    { min: 500000, max: 1000000, rate: 20 },
                    { min: 1000000, max: Infinity, rate: 30 }
                ]
            },
            rebateLimit: 500000,
            rebateMax: 12500,
            surchargeCap: 0.37
        },
        surcharge: [
            { above: 5000000, rate: 0.10 },
            { above: 10000000, rate: 0.15 },
            { above: 20000000, rate: 0.25 },
            { above: 50000000, rate: 0.37 }
        ]
    };

    function ageBand(age) {
        if (typeof age === 'string') return age;
        if (age >= 80) return 'above80';
        if (age >= 60) return '60to80';
        return 'below60';
    }

    function slabsFor(regime, age) {
        return regime === 'new' ? RULES.new.slabs : RULES.old.slabsByAge[ageBand(age)];
    }

    function slabTax(income, slabs) {
        var tax = 0, breakdown = [];
        slabs.forEach(function (s) {
            if (income > s.min) {
                var part = Math.min(income, s.max) - s.min;
                var t = part * s.rate / 100;
                tax += t;
                breakdown.push({ min: s.min, max: s.max, rate: s.rate, amount: part, tax: t });
            }
        });
        return { tax: tax, breakdown: breakdown };
    }

    function surchargeRate(income, cap) {
        var r = 0;
        RULES.surcharge.forEach(function (s) { if (income > s.above) r = s.rate; });
        return Math.min(r, cap);
    }

    /*
     * Tax on taxable income (after all deductions).
     * Returns { slabTax, rebate, surcharge, cess, total, breakdown }.
     */
    function computeTax(taxableIncome, regime, age) {
        var income = Math.max(0, taxableIncome || 0);
        var cfg = regime === 'new' ? RULES.new : RULES.old;
        var slabs = slabsFor(regime, age);
        var base = slabTax(income, slabs);
        var tax = base.tax;

        // Section 87A rebate (with marginal relief in the new regime)
        var rebate = 0;
        if (income <= cfg.rebateLimit) {
            rebate = Math.min(tax, cfg.rebateMax);
        } else if (regime === 'new') {
            var excess = income - cfg.rebateLimit;
            if (tax > excess) rebate = tax - excess;
        }
        var afterRebate = tax - rebate;

        // Surcharge with marginal relief at each threshold
        var sRate = surchargeRate(income, cfg.surchargeCap);
        var surcharge = afterRebate * sRate;
        if (sRate > 0) {
            var threshold = 0, prevRate = 0;
            RULES.surcharge.forEach(function (s) {
                if (income > s.above && Math.min(s.rate, cfg.surchargeCap) === sRate) {
                    if (!threshold) threshold = s.above;
                }
            });
            RULES.surcharge.forEach(function (s) {
                if (s.above < threshold) prevRate = Math.min(s.rate, cfg.surchargeCap);
            });
            var atThreshold = slabTax(threshold, slabs).tax * (1 + prevRate);
            var maxAllowed = atThreshold + (income - threshold);
            if (afterRebate + surcharge > maxAllowed) surcharge = Math.max(0, maxAllowed - afterRebate);
        }

        var cess = (afterRebate + surcharge) * RULES.cessRate;
        return {
            slabTax: tax,
            rebate: rebate,
            surcharge: surcharge,
            cess: cess,
            total: afterRebate + surcharge + cess,
            breakdown: base.breakdown
        };
    }

    global.IndiaTax = {
        RULES: RULES,
        computeTax: computeTax,
        slabsFor: slabsFor,
        standardDeduction: function (regime) { return regime === 'new' ? RULES.new.standardDeduction : RULES.old.standardDeduction; }
    };
})(window);
