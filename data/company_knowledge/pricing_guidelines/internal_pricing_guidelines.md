# Internal Pricing Guidelines

## Purpose

This document provides internal pricing guidance for TechNova Solutions Pvt. Ltd. bid teams. It is used for effort estimation, internal costing, margin planning, and risk adjustment. It does not represent customer-facing pricing and must not be shared externally.

## Effort Estimation

Effort estimates should be prepared using role-wise work breakdown, delivery phases, complexity factors, and assumptions. Each estimate must include:

- Discovery and requirements effort
- Architecture and design effort
- Build and configuration effort
- Testing and quality assurance effort
- DevOps and environment setup
- Project management and governance
- Security review and compliance support
- Deployment and hypercare
- Documentation and knowledge transfer

Complexity multipliers:

- Low complexity: 0.85 to 1.00
- Medium complexity: 1.00 to 1.25
- High complexity: 1.25 to 1.60
- Very high complexity: 1.60 to 2.00, requires leadership approval

## Internal Role Rates

The following internal daily rates are for costing only:

| Role | Internal Daily Rate INR |
|---|---:|
| Program Manager | 22000 |
| Delivery Manager | 20000 |
| Solution Architect | 26000 |
| Cloud Architect | 25000 |
| Security Consultant | 24000 |
| Business Analyst | 15000 |
| Data Scientist | 23000 |
| Data Engineer | 19000 |
| Application Engineer | 17000 |
| DevOps Engineer | 19000 |
| QA Engineer | 13000 |
| UI Engineer | 16000 |
| Support Engineer | 12000 |

## Risk Buffer

Add a delivery risk buffer based on project uncertainty:

- Low risk: 5 percent
- Medium risk: 10 percent
- High risk: 15 to 20 percent

Risk buffer should be applied to effort before margin calculation. High-risk buffers require delivery head approval.

## Margin Guidelines

Target gross margin guidance:

- Strategic logo or reference account: 18 to 22 percent
- Standard enterprise project: 24 to 30 percent
- High-risk fixed-price project: 30 to 35 percent
- Staff augmentation or managed capacity: 20 to 26 percent

Do not reduce margin below 18 percent without approval from finance and business leadership.

## Cost Calculation Method

Recommended internal calculation:

1. Estimate role-wise effort in person-days.
2. Multiply each role effort by internal daily rate.
3. Add risk buffer based on delivery and commercial risk.
4. Add third-party costs, travel, and special infrastructure if applicable.
5. Apply target margin to calculate recommended bid price.
6. Review payment terms, cash flow, warranty, and penalty exposure before final approval.

Formula:

`estimated_cost = sum(role_days * role_daily_rate) + risk_buffer + approved_expenses`

`recommended_bid_price = estimated_cost / (1 - target_margin)`

## Approval Rules

- Any fixed-price bid above INR 2 crore requires delivery head and finance review.
- Any bid with uncapped liability must be escalated to legal and executive leadership.
- Any bid requiring 24x7 support must include support staffing and escalation cost.
- Any AI solution using sensitive personal data must include security and governance effort.
