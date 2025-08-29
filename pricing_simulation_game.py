import random
import math
from dataclasses import dataclass
from typing import List, Dict


@dataclass
class Financials:
    # Income Statement
    volume: float = 10000
    premiums: float = 9000000
    claims: float   =  5500000
    expenses: float =  2000000
    net_income: float = premiums - claims - expenses
    # Balance Sheet
    cash: float = 500000.0  # Starting cash
    investments: float = 500000.0
    receivables: float = 0.0
    claim_reserves: float = 0.0
    initial_capital: float = 1000000.0  # Initial equity contribution
    retained_earnings: float = 0.0
    # Capital Adequacy
    available_capital: float = initial_capital  # Initial capital
    required_capital: float = 500000.0  # Initial requirement
    solvency_ratio: float = available_capital / required_capital  # Available / Required
    regulatory_penalty: float = 0
    book_value: float = cash + investments + receivables - claim_reserves
    pe_multiple: float = 10 + 5 * (net_income / max(100000, book_value))
    shares_outstanding: float = 100000
    share_price: float = (book_value * pe_multiple / shares_outstanding) / 1.75


class Company:
    def __init__(self, name: str):
        self.name = name
        self.financials = Financials()
        self.base_premium = 1000  # Base premium per policy
        self.history = []  # Store financials each round
        self.decision_history = []
        self.is_insolvent = False
        self.previous_reserve_conservatism = 'medium'

    def update_financials(self, decisions: Dict, all_decisions: List[Dict], round_num: int, market_conditions: Dict):
        if self.is_insolvent:
            return

        # Extract decisions
        price_increase = decisions['price_increase']  # -0.1 to 0.1
        underwriting_quality = decisions['underwriting_quality']  # high, medium, low
        brokerage = decisions['brokerage']  # high, medium, low
        marketing_spend = decisions['marketing_spend']  # high, medium, low
        reserve_conservatism = decisions['reserve_conservatism']  # high, medium, low
        capital_raise = decisions['capital_raise']  # none, low, high
        reinsurance = decisions['reinsurance']  # high, medium, low
        asset_allocation_risk = decisions['asset_allocation_risk']  # high, medium, low

        self.decision_history.append(decisions)

        # Handle capital raise
        capital_raised = {'none': 0.0, 'low': 250000.0, 'high': 1000000.0}[capital_raise]
        if capital_raised > 0:
            self.financials.cash += capital_raised
            # Dilute shares
            dilution_factor = capital_raised / (self.financials.share_price * self.financials.shares_outstanding)
            self.shares_outstanding = int(self.financials.shares_outstanding * (1 + dilution_factor))
            self.financials.initial_capital += capital_raised

        # Calculate average price increase (excluding insolvent teams)
        active_price_increases = [d['price_increase'] for d in all_decisions if not d.get('is_insolvent', False)]
        avg_price_increase = sum(active_price_increases) / max(1, len(active_price_increases))

        # Simulate volumes (policies sold)
        price_elasticity = -0.5  # Higher prices reduce volume
        competition_sensitivity = 0.3  # Sensitivity to relative pricing
        competitive_pricing_factor = competition_sensitivity * (avg_price_increase - price_increase)
        volume_change = price_elasticity * price_increase + competitive_pricing_factor
        if brokerage == 'high':
            volume_change += 0.04
        elif brokerage == 'medium':
            volume_change += 0.02
        if marketing_spend == 'high':
            volume_change += 0.05
        elif marketing_spend == 'medium':
            volume_change += 0.025
        # Random market fluctuation
        volume_change += random.uniform(0, 0)
        self.financials.volume = self.financials.volume * (1 + volume_change)

        # Calculate premiums
        premium_per_policy = self.base_premium * (1 + price_increase)
        self.financials.premiums = self.financials.volume * premium_per_policy
        self.financials.receivables = self.financials.premiums * 0.2  # 20% of premiums are receivables

        # Simulate gross claims
        base_loss_ratio = {'high': 0.6, 'medium': 0.7, 'low': 0.8}[underwriting_quality]
        # Apply market-wide catastrophic event with reinsurance reduction
        if market_conditions['catastrophe_occurred']:
            catastrophe_loss_increase = 0.3
            reinsurance_catastrophe_reduction = {'high': 0.5, 'medium': 0.3, 'low': 0.1}[reinsurance]
            catastrophe_loss_increase *= (1 - reinsurance_catastrophe_reduction)
            base_loss_ratio += catastrophe_loss_increase
        gross_claims = self.financials.premiums * base_loss_ratio * random.uniform(1, 1)

        # Apply reinsurance
        reinsurance_premium_rate = {'high': 0.15, 'medium': 0.10, 'low': 0.05}[reinsurance]
        reinsurance_ceding_rate = {'high': 0.40, 'medium': 0.25, 'low': 0.10}[reinsurance]
        reinsurance_capital_reduction = {'high': 0.30, 'medium': 0.20, 'low': 0.10}[reinsurance]
        reinsurance_premium = self.financials.premiums * reinsurance_premium_rate
        self.financials.claims = gross_claims * (1 - reinsurance_ceding_rate)

        # Simulate expenses
        fixed_costs = 200000.0
        brokerage_cost = {'high': 0.1, 'medium': 0.05, 'low': 0.02}[brokerage] * self.financials.premiums
        marketing_cost = {'high': 150000, 'medium': 75000, 'low': 25000}[marketing_spend]
        self.financials.expenses = fixed_costs + brokerage_cost + marketing_cost + reinsurance_premium

        # Apply regulatory penalty for low reserves (sets penalty for next round)
        reserve_multiplier = {'high': 1.10, 'medium': 1.0, 'low': 0.90}[reserve_conservatism]
        if self.previous_reserve_conservatism == 'low':
            reserve_shortfall = self.financials.claims * (1.0 - reserve_multiplier)  # Shortfall if reserved at medium
            self.financials.regulatory_penalty = 7 * reserve_shortfall  # 20% of shortfall as capital charge
            print(f"{self.name} flagged for low reserves; regulatory capital charge of ${self.financials.regulatory_penalty:,.2f} applied")
        else:
            self.financials.regulatory_penalty = 0.0  # Reset penalty if not triggered
        
        # Net income
        self.financials.net_income = self.financials.premiums - self.financials.claims - self.financials.expenses

        # Update balance sheet
        self.financials.cash += self.financials.net_income
        # Apply investment returns based on asset allocation and market crash
        if market_conditions['investment_returns'] == 'High':
            return_rates = {'high': 0.10, 'medium': 0.05, 'low': 0.01}
            volatility_ranges = {'high': (1, 1), 'medium': (1, 1), 'low': (1, 1)}
        elif market_conditions['investment_returns'] == 'Med':
            return_rates = {'high': 0.05, 'medium': 0.03, 'low': 0.01}
            volatility_ranges = {'high': (1, 1), 'medium': (1, 1), 'low': (1, 1)}
        elif market_conditions['investment_returns'] == 'Low':
            return_rates = {'high': -0.20, 'medium': -0.05, 'low': -0.01}
            volatility_ranges = {'high': (1, 1), 'medium': (1, 1), 'low': (1, 1)}
        else:
            raise ValueError('Investment_returns must be high/med/low')
        
        base_return = return_rates[asset_allocation_risk]
        volatility_min, volatility_max = volatility_ranges[asset_allocation_risk]
        return_multiplier = random.uniform(volatility_min, volatility_max)
        self.financials.investments *= (1 + base_return * return_multiplier)
        
        self.financials.claim_reserves = self.financials.claims * reserve_multiplier
        self.financials.retained_earnings += self.financials.net_income

        # Calculate capital adequacy
        self.financials.available_capital = self.financials.initial_capital + self.financials.retained_earnings
        risk_based_capital = 0.2 * self.financials.premiums + 0.5 * self.financials.claim_reserves
        investment_risk_factor = {'high': 0.10, 'medium': 0.05, 'low': 0.0}[asset_allocation_risk]
        self.financials.required_capital = (
            risk_based_capital * (1 - reinsurance_capital_reduction) +
            250000.0 +  # Baseline regulatory requirement
            investment_risk_factor * self.financials.investments +
            self.financials.regulatory_penalty  # Apply regulatory penalty from previous round
        )
        self.financials.solvency_ratio = self.financials.available_capital / max(1, self.financials.required_capital)

        # Check for insolvency
        if self.financials.solvency_ratio < 0.5:
            self.is_insolvent = True
            self.financials.share_price = 0.0
            return

        # Update share price
        self.financials.book_value = (
            self.financials.cash + self.financials.investments + self.financials.receivables -
            self.financials.claim_reserves
        )
        self.financials.pe_multiple = 10 + 5 * (self.financials.net_income / max(100000, self.financials.book_value))  # Adjust by profitability

        # Adjust for solvency
        if self.financials.solvency_ratio < 1.0:
            solvency_multiplier = 0.5  # Penalty for low solvency
        elif self.financials.solvency_ratio > 1.5:
            solvency_multiplier = 0.9  # Slight penalty for over-capitalization
        else:
            solvency_multiplier = 1.0
        self.financials.share_price = (self.financials.book_value * self.financials.pe_multiple / self.shares_outstanding) * solvency_multiplier / 1.75
        
        self.previous_reserve_conservatism = reserve_conservatism

        # Store history
        self.history.append(self.financials)
        self.financials = Financials(
            volume=self.financials.volume,
            premiums=self.financials.premiums,
            claims=self.financials.claims,
            expenses=self.financials.expenses,
            net_income=self.financials.net_income,
            cash=self.financials.cash,
            investments=self.financials.investments,
            receivables=self.financials.receivables,
            claim_reserves=self.financials.claim_reserves,
            initial_capital=self.financials.initial_capital,
            retained_earnings=self.financials.retained_earnings,
            available_capital=self.financials.available_capital,
            required_capital=self.financials.required_capital,
            solvency_ratio=self.financials.solvency_ratio,
            regulatory_penalty=self.financials.regulatory_penalty,
            book_value = self.financials.book_value,
            pe_multiple = self.financials.pe_multiple,
            shares_outstanding = self.financials.shares_outstanding,
            share_price = self.financials.share_price
        )






def simulate_game(num_teams: int, num_rounds: int = 5):
    companies = [Company(f"Team {i+1}") for i in range(num_teams)]
    
    for round_num in range(1, num_rounds + 1):
        print(f"\nRound {round_num}")
        # Determine if a market-wide catastrophic event occurs
        catastrophe_occurred = random.random() < 0.05
        if catastrophe_occurred:
            print("Market-wide catastrophic event occurred!")
        # Determine if a market-wide market crash occurs
        market_crash_occurred = random.random() < 0.05
        if market_crash_occurred:
            print("Market-wide market crash occurred!")
        
        # Collect all decisions first
        all_decisions = []
        for company in companies:
            if company.is_insolvent:
                all_decisions.append({'is_insolvent': True})
                continue
            # Simulate team decisions (random for demo)
            decisions = {
                'price_increase': random.uniform(-0.1, 0.1),
                'underwriting_quality': random.choice(['high', 'medium', 'low']),
                'brokerage': random.choice(['high', 'medium', 'low']),
                'marketing_spend': random.choice(['high', 'medium', 'low']),
                'reserve_conservatism': random.choice(['high', 'medium', 'low']),
                'capital_raise': random.choice(['none', 'low', 'high']),
                'reinsurance': random.choice(['high', 'medium', 'low']),
                'asset_allocation_risk': random.choice(['high', 'medium', 'low'])
            }
            all_decisions.append(decisions)
        
        # Update each company with all decisions and event flags
        for company, decisions in zip(companies, all_decisions):
            if company.is_insolvent:
                print(f"{company.name} is insolvent and out of the game.")
                continue
            print(f"{company.name} Decisions: {decisions}")
            company.update_financials(decisions, all_decisions, round_num, catastrophe_occurred, market_crash_occurred)
            
            # Print financials
            print(f"{company.name} Financials:")
            print(f"  Premiums: ${company.history[-1].premiums:,.2f}")
            print(f"  Claims: ${company.history[-1].claims:,.2f}")
            print(f"  Expenses: ${company.history[-1].expenses:,.2f}")
            print(f"  Net Income: ${company.history[-1].net_income:,.2f}")
            print(f"  Cash: ${company.financials.cash:,.2f}")
            print(f"  Investments: ${company.financials.investments:,.2f}")
            print(f"  Claim Reserves: ${company.financials.claim_reserves:,.2f}")
            print(f"  Retained Earnings: ${company.financials.retained_earnings:,.2f}")
            print(f"  Regulatory Penalty: ${company.financials.regulatory_penalty:,.2f}")
            print(f"  Solvency Ratio: {company.financials.solvency_ratio:.2%}")
            print(f"  Share Price: ${company.share_price:,.2f}")

    # Determine winner
    active_companies = [c for c in companies if not c.is_insolvent]
    if not active_companies:
        print("\nGame Over! All companies are insolvent.")
        return
    winner = max(active_companies, key=lambda c: c.share_price)
    print(f"\nGame Over! Winner: {winner.name} with Share Price ${winner.share_price:,.2f}")
    return(companies)
