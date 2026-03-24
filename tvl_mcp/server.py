"""Personnel Cost Calculator MCP Server

This module provides MCP (Model Context Protocol) tools to calculate
personnel costs based on TVL salary tables.
"""

from pathlib import Path
import pandas as pd
from mcp.server.fastmcp import FastMCP
from datetime import datetime
from dateutil.relativedelta import relativedelta
import re


# Initialize FastMCP server
mcp = FastMCP("personnell-assistant")


# --------------------------------------------------------------------
# Helper Functions
# --------------------------------------------------------------------

def load_salary_tables_by_period():
    """
    Load all salary CSV files (YYYYMM.csv format) and return a sorted list
    of tuples: (effective_date, DataFrame).
    
    Each file represents salary costs effective from that month onwards.
    """
    base_dir = Path(__file__).parent
    csv_files = []
    
    # Find all files matching YYYYMM.csv pattern
    for csv_file in base_dir.glob("*.csv"):
        match = re.match(r"(\d{6})\.csv", csv_file.name)
        if match:
            yyyymm = match.group(1)
            year = int(yyyymm[:4])
            month = int(yyyymm[4:])
            effective_date = datetime(year, month, 1)
            df = pd.read_csv(csv_file)
            csv_files.append((effective_date, df))
    
    # Sort by date (earliest first)
    csv_files.sort(key=lambda x: x[0])
    return csv_files


def get_salary_table_for_date(salary_tables, target_date):
    """
    Find the appropriate salary table for a given date.
    Returns the most recent salary table that is effective on or before the target date.
    """
    applicable_table = None
    for effective_date, table in salary_tables:
        if effective_date <= target_date:
            applicable_table = table
        else:
            break
    return applicable_table


def parse_euro(value_str: str) -> float:
    """Convert strings like '6,322.63 €' into float 6322.63."""
    if isinstance(value_str, (float, int)):
        return float(value_str)
    s = value_str.replace("€", "").strip()
    s = s.replace(",", "")  # remove thousands separator
    return float(s)


def format_euro(value: float) -> str:
    """Format a float as Euro currency."""
    return f"{value:,.2f} €"


def get_salary(table: pd.DataFrame, pay_group: str, level: int) -> float:
    """
    Look up the monthly salary for the given pay group (EG)
    and level (1..6) in the given table.
    """
    row = table.loc[table["EG"] == pay_group].iloc[0]
    col_name = f"Stufe {level}"
    return parse_euro(row[col_name])


def determine_jsz_rate(pay_group: str, level: int) -> float:
    """
    Determine the yearly special-payment rate (JSZ_Satz).
    Returns the rate (e.g. 0.8743 == 87.43 %).
    """
    if pay_group in {"4", "3", "2Ü", "2", "1"}:
        return 0.8743
    if pay_group in {"5", "6", "7", "8"}:
        return 0.8814
    if pay_group in {"9a", "9b", "10", "11"}:
        return 0.7435
    if pay_group in {"12", "13"}:
        return 0.4647
    if pay_group == "13Ü":
        if level <= 4:
            return 0.4647
        else:
            return 0.3253
    if pay_group in {"15Ü", "15", "14"}:
        return 0.3253
    return 0.0


# Load salary tables once at module level
salary_tables = load_salary_tables_by_period()


@mcp.tool()
def compute_position_cost(
    start_date: str,
    end_date: str,
    pay_group: str = "13",
    level: int = 3,
    fte: float = 1.0
) -> str:
    """
    Calculate personnel costs for a position based on TVöD salary tables
    over a specified date range.
    
    Args:
        start_date: Start date in YYYY-MM-DD format (default: "2025-01-01")
        end_date: End date in YYYY-MM-DD format (default: "2025-12-31")
        pay_group: Entgeltgruppe (e.g., "E13", "13", "15Ü", "9a")
        level: Stufe (1-6)
        fte: Vollzeitäquivalent (full-time equivalent, e.g., 1.0 for full-time)
    
    Returns:
        String containing cost totals for the specified period
    """
    # defaults
    health_insurance: float = 8.55,
    pension_insurance: float = 9.30,
    care_insurance: float = 1.30,
    unemployment_insurance: float = 1.30,
    levy2: float = 0.48,
    vbl_contribution: float = 3.06,
    other_employer_costs: float = 0.69

    # Parse dates
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    if pay_group.startswith("E"):
        pay_group = pay_group[1:]  # Remove leading 'E' if present

    # Calculate total rates
    sv_rate_total = (
        health_insurance +
        pension_insurance +
        care_insurance +
        unemployment_insurance +
        levy2
    )
    sv_rate = sv_rate_total / 100.0

    vbl_rate_total = vbl_contribution + other_employer_costs
    vbl_rate = vbl_rate_total / 100.0

    # Calculate costs month by month
    total_gross = 0.0
    total_special_payment = 0.0
    current_date = datetime(start.year, start.month, 1)
    end_of_period = datetime(end.year, end.month, 1)
    
    jsz_rate = determine_jsz_rate(pay_group, level)
    
    while current_date <= end_of_period:
        # Get the appropriate salary table for this month
        table = get_salary_table_for_date(salary_tables, current_date)
        
        if table is None:
            raise ValueError(f"No salary table found for date {current_date.strftime('%Y-%m-%d')}")
        
        # Get monthly salary
        monthly_salary = get_salary(table, pay_group, level)
        
        # Calculate special payment (once per year, typically in November/December)
        # For simplicity, we calculate it proportionally across all months
        special_payment_monthly = (monthly_salary * fte * jsz_rate) / 12.0
        
        total_gross += monthly_salary * fte
        total_special_payment += special_payment_monthly
        
        # Move to next month
        current_date += relativedelta(months=1)
    
    # Calculate totals
    total_gross_plus_special = total_gross + total_special_payment
    total_sv = total_gross_plus_special * sv_rate
    total_vbl = total_gross_plus_special * vbl_rate
    total_cost = total_gross_plus_special + total_sv + total_vbl
    
    # Format output
    months_count = (end.year - start.year) * 12 + (end.month - start.month) + 1
    result = f"""Kosten für den Zeitraum {start_date} bis {end_date} ({months_count} Monate):
Bruttogehalt inkl. anteilige Sonderzahlung: {format_euro(total_gross_plus_special)}
AG-Sozialversicherung: {format_euro(total_sv)}
VBL & Sonstiges: {format_euro(total_vbl)}
AG-Gesamtaufwand: {format_euro(total_cost)}"""

    return result




def main():
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
