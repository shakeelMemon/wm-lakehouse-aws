"""Synthetic wealth-management document corpus for the Cortex RAG layer.

Every document is fictional and is written for demonstration only. IDs follow the
lakehouse conventions (household HH000012, advisor ADV0007, client CL0000031) so the
documents line up with the structured gold tables.

Each page is a list of (heading, paragraph) pairs and renders as exactly one PDF page.
Facts are deliberately distinct across documents so a labelled question has one
correct (file, page).
"""

DISCLAIMER = "Synthetic document created for a portfolio demonstration. Not investment advice."

DOCUMENTS = [
    {
        "file_name": "IPS_HH000012_2026.pdf",
        "title": "Investment Policy Statement - Household HH000012 (Tremblay)",
        "doc_type": "investment_policy_statement",
        "household_id": "HH000012",
        "advisor_id": "ADV0007",
        "as_of_date": "2026-03-15",
        "pages": [
            [
                ("Household profile",
                 "Household HH000012 (the Tremblay household) is served by advisor ADV0007 and belongs to the "
                 "Mass Affluent segment. Members are Marie Tremblay (client CL0000031) and Luc Tremblay "
                 "(client CL0000032). Accounts held: two RRSPs, two TFSAs and one joint non-registered account."),
                ("Objectives and risk profile",
                 "The primary objective is retirement income starting in 2038. The agreed risk profile is "
                 "Balanced. The household can tolerate a temporary decline of about 15 percent in a severe market."),
                ("Target asset mix",
                 "The target asset mix for household HH000012 is 55 percent equities, 40 percent fixed income "
                 "and 5 percent cash and equivalents."),
            ],
            [
                ("Rebalancing",
                 "The portfolio is reviewed every quarter. It is rebalanced when any asset class drifts more than "
                 "5 percentage points away from its target weight. New contributions are invested toward the "
                 "most underweight asset class first."),
                ("Investment restrictions",
                 "The Tremblay household does not want to own tobacco or cannabis producers. No single security "
                 "may exceed 8 percent of total household assets."),
                ("Review schedule",
                 "This statement is reviewed with the clients every March, or sooner after a material change in "
                 "their circumstances."),
            ],
        ],
    },
    {
        "file_name": "IPS_HH000027_2026.pdf",
        "title": "Investment Policy Statement - Household HH000027 (Okafor)",
        "doc_type": "investment_policy_statement",
        "household_id": "HH000027",
        "advisor_id": "ADV0003",
        "as_of_date": "2026-02-10",
        "pages": [
            [
                ("Household profile",
                 "Household HH000027 (the Okafor household) is served by advisor ADV0003 and belongs to the High "
                 "Net Worth segment. Members are Chidi Okafor (client CL0000071) and Grace Okafor (client "
                 "CL0000072)."),
                ("Objectives and risk profile",
                 "The objective is long-term growth. The agreed risk profile is Growth. The target asset mix is "
                 "75 percent equities, 20 percent fixed income and 5 percent cash."),
                ("Liquidity needs",
                 "The household plans to buy a cottage in June 2027. An amount of 250,000 dollars is reserved for "
                 "the purchase and is held in a high-interest savings ETF, outside the growth portfolio."),
            ],
            [
                ("Tax management",
                 "Capital losses are harvested each December in the non-registered account. US-listed "
                 "dividend-paying holdings are kept in the RRSP, where the treaty exempts them from US withholding "
                 "tax on dividends."),
                ("Asset location",
                 "Canadian dividend payers are held in the non-registered account to use the dividend tax credit. "
                 "Fixed income is held in the RRSPs first."),
            ],
        ],
    },
    {
        "file_name": "IPS_HH000045_2026.pdf",
        "title": "Investment Policy Statement - Household HH000045 (Chen)",
        "doc_type": "investment_policy_statement",
        "household_id": "HH000045",
        "advisor_id": "ADV0011",
        "as_of_date": "2026-01-20",
        "pages": [
            [
                ("Household profile",
                 "Household HH000045 (the Chen family) is served by advisor ADV0011 and belongs to the Ultra High "
                 "Net Worth segment. Members are David Chen (client CL0000118) and Linda Chen (client CL0000119)."),
                ("Objectives and risk profile",
                 "The objective is a reliable income in retirement. The agreed risk profile is Income. The target "
                 "asset mix is 35 percent equities, 60 percent fixed income and 5 percent cash."),
                ("Withdrawals",
                 "Both clients hold RRIF accounts. The RRIF minimum withdrawals are paid monthly on the 15th of each "
                 "month into the joint chequing account."),
            ],
            [
                ("Concentration risk",
                 "David Chen holds shares of his former employer, Northwind Energy, equal to 22 percent of household "
                 "assets. The plan is to reduce this position to under 10 percent over three years, selling in "
                 "the non-registered account to spread the capital gains."),
                ("Responsible investing",
                 "The household excludes thermal coal producers and weapons manufacturers from all accounts."),
            ],
        ],
    },
    {
        "file_name": "Quarterly_Commentary_Q2_2026.pdf",
        "title": "Quarterly Market Commentary - Q2 2026",
        "doc_type": "market_commentary",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-06-30",
        "pages": [
            [
                ("Markets in the quarter",
                 "In this illustrative quarter the Bank of Canada cut its overnight rate by 25 basis points to "
                 "2.50 percent in June. Canadian equities returned 4.1 percent and the Canadian bond universe "
                 "returned 1.2 percent."),
                ("Portfolio positioning",
                 "Our model portfolios added to short-term corporate bonds, which offer higher yields than "
                 "government bonds with limited sensitivity to interest rates."),
            ],
            [
                ("Currency",
                 "The Canadian dollar weakened against the US dollar during the quarter. We kept the currency hedge "
                 "on US equity holdings at 50 percent, so half of that exposure is protected against exchange-rate "
                 "moves."),
                ("Outlook",
                 "We expect slower growth in the second half of the year and remain neutral on equities."),
            ],
        ],
    },
    {
        "file_name": "Quarterly_Commentary_Q3_2026.pdf",
        "title": "Quarterly Market Commentary - Q3 2026",
        "doc_type": "market_commentary",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-09-30",
        "pages": [
            [
                ("Markets in the quarter",
                 "In this illustrative quarter Canadian equities returned 2.3 percent. Energy shares lagged as oil "
                 "prices fell, and technology shares rallied strongly."),
                ("Portfolio positioning",
                 "We reduced the overweight in energy to neutral and trimmed technology holdings after the rally "
                 "to lock in gains."),
            ],
            [
                ("Model portfolio changes",
                 "The Balanced model moved 2 percent from cash into the WM Global Infrastructure Fund to add "
                 "inflation-linked income. The Growth and Income models were unchanged."),
                ("Outlook",
                 "We see opportunities in infrastructure and high-quality dividend payers."),
            ],
        ],
    },
    {
        "file_name": "Fund_Facts_WM_Canadian_Dividend_Fund.pdf",
        "title": "Fund Facts - WM Canadian Dividend Fund",
        "doc_type": "fund_facts",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-06-30",
        "pages": [
            [
                ("Quick facts",
                 "Fund code WMF101. Inception date: May 1, 2014. Management expense ratio (MER): 0.85 percent. "
                 "Risk rating: Low to Medium. Distributions are paid monthly. Minimum initial investment: 500 dollars."),
                ("What the fund invests in",
                 "Large Canadian companies with a history of paying and growing dividends. Top holdings include "
                 "Maple Bank Corp, Laurentian Pipelines and Prairie Telecom."),
            ],
            [
                ("How the fund has performed",
                 "One-year return: 9.4 percent. Five-year annualized return: 7.1 percent. The fund had a negative "
                 "calendar-year return in 1 of the last 10 years."),
                ("Who the fund is for",
                 "Investors who want income and long-term growth and can accept some ups and downs."),
            ],
        ],
    },
    {
        "file_name": "Fund_Facts_WM_Global_Balanced_Fund.pdf",
        "title": "Fund Facts - WM Global Balanced Fund",
        "doc_type": "fund_facts",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-06-30",
        "pages": [
            [
                ("Quick facts",
                 "Fund code WMF205. Inception date: September 15, 2017. Management expense ratio (MER): 1.10 percent. "
                 "Risk rating: Medium. Distributions are paid quarterly."),
                ("What the fund invests in",
                 "A mix of about 60 percent global equities and 40 percent global bonds. Foreign bond holdings are "
                 "hedged back to Canadian dollars; equity holdings are not hedged."),
            ],
            [
                ("How the fund has performed",
                 "One-year return: 8.2 percent. Three-year annualized return: 6.0 percent."),
                ("Who the fund is for",
                 "Investors who want one diversified fund for a medium-term goal."),
            ],
        ],
    },
    {
        "file_name": "Suitability_KYC_Policy_2026.pdf",
        "title": "Suitability and Know-Your-Client Policy 2026",
        "doc_type": "policy",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-01-01",
        "pages": [
            [
                ("Know-your-client updates",
                 "Advisors must refresh each client's know-your-client (KYC) information at least every 36 months, "
                 "and within 30 days of a material change such as marriage, job loss or an inheritance."),
                ("Leverage",
                 "Leveraged investment strategies, including borrowing to invest, are not permitted for clients with "
                 "a Conservative or Balanced risk profile."),
                ("Concentration",
                 "A single security above 10 percent of a client's investable assets requires documented "
                 "justification and branch manager approval."),
            ],
            [
                ("Vulnerable clients",
                 "At account opening the advisor must ask every client to name a trusted contact person. If "
                 "financial exploitation of a vulnerable client is suspected, the firm may place a temporary hold "
                 "on a transaction for up to 30 business days."),
                ("Records",
                 "Suitability assessments are recorded in the CRM before any trade is placed."),
            ],
        ],
    },
    {
        "file_name": "Fee_Schedule_2026.pdf",
        "title": "Advisory Fee Schedule 2026",
        "doc_type": "fee_schedule",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-01-01",
        "pages": [
            [
                ("Tiered advisory fee",
                 "The annual advisory fee is 1.25 percent on the first 1 million dollars of assets, 0.95 percent on "
                 "assets from 1 million to 5 million dollars, and 0.65 percent on assets above 5 million dollars."),
                ("Household linking",
                 "Accounts belonging to the same household are combined to reach the fee breakpoints, so related "
                 "accounts pay the lower rate together."),
            ],
            [
                ("Other charges",
                 "The annual administration fee is waived for RESP and TFSA accounts. A transfer-out fee of 150 "
                 "dollars per account applies when assets move to another firm."),
                ("Billing",
                 "Fees are billed quarterly in arrears and are deducted from the largest non-registered account "
                 "unless the client chooses otherwise."),
            ],
        ],
    },
    {
        "file_name": "Complaint_Handling_Procedure_2026.pdf",
        "title": "Client Complaint Handling Procedure 2026",
        "doc_type": "procedure",
        "household_id": "",
        "advisor_id": "",
        "as_of_date": "2026-01-01",
        "pages": [
            [
                ("Receiving a complaint",
                 "Every complaint is logged in the CRM within 1 business day. The client receives a written "
                 "acknowledgement within 5 business days."),
                ("Investigation",
                 "The compliance team investigates and sends a substantive response within 90 days."),
            ],
            [
                ("Escalation",
                 "If the complaint is not resolved within 90 days, or the client disagrees with our response, the "
                 "client may take it to the Ombudsman for Banking Services and Investments (OBSI), an independent "
                 "dispute-resolution service, free of charge."),
                ("Reporting",
                 "Complaint volumes and resolution times are reported to the board every quarter."),
            ],
        ],
    },
]
