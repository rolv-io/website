# Terms of Service

Last updated: December 25, 2026

Welcome to **rolv**. By accessing or using the rolv desktop application or website (the "Service"), operated by **rolv technologies LLC** ("we", "our", or "us"), you agree to these Terms of Service. If you do not agree, do not use the Service.

## 1. Description of Service

rolv is a desktop application for AI-assisted scientific data analysis, workflow building, and literature research. We offer the following plans (details at [rolv.io/plans.html](https://rolv.io/plans.html)):

- **Free ($0):** Local execution, Bring Your Own Key (BYOK), offline Ollama support, local MCP server, 1 remote SSH target, Cloud Recipe Library browsing, and a 7-day Pro trial with 10,000 starter Sovereign AI credits.
- **Academic ($0):** Automatically available to verified university and research institute email addresses. Includes 10,000 starter Sovereign AI credits (valid for 3 months), 5 active Cloud Recipe slots (plus bonus slots for approved contributions), 200 daily Cloud RAG searches, recipe publishing, Clean Overwrite updates, and 3 remote SSH targets.
- **Pro ($9.99/month):** Optional monthly subscription with 10,000 monthly Sovereign AI credits, a 10M monthly token cap (500K daily baseline), unlimited Cloud Recipe slots and daily Cloud RAG searches, unlimited remote SSH targets, Cloud semantic embeddings, Smart Merge, and access to one-time Credit Top-Ups.
- **Pro+ ($19.99/month):** Optional monthly subscription with everything in Pro, plus 25,000 monthly Sovereign AI credits, a 20M monthly token cap (1M daily baseline), and 1 monthly in-app recipe review and support check.
- **Credit Top-Ups (one-time):** Optional packs available to active Pro and Pro+ subscribers — $10 (10,000 credits), $20 (20,000 credits), and $50 (50,000 credits).

We may modify, suspend, or discontinue any part of the Service, or update plan features and pricing with advance notice for active subscribers.

## 2. Billing, Subscriptions, and Merchant of Record

Our order process is conducted by our online reseller **Paddle.com**. Paddle.com is the Merchant of Record for all paid subscriptions and credit top-ups. Paddle handles payment processing, order inquiries, invoicing, and applicable VAT, GST, or sales taxes. All purchases are subject to [Paddle's Buyer Terms](https://www.paddle.com/legal/checkout-buyer-terms).

- **Automatic Renewal:** Pro and Pro+ subscriptions are billed monthly and renew automatically unless canceled before the next billing date. You can cancel anytime through the billing portal or by contacting [hello@rolv.io](mailto:hello@rolv.io). When you cancel, you retain access to your paid plan through the end of the current paid billing period.
- **Credits:** Monthly subscription credits reset at the start of each billing cycle and do not roll over. One-time Credit Top-Ups (available to active Pro and Pro+ subscribers) do not reset monthly and remain valid for 6 months from the date of purchase.
- **Price and Credit-Rate Changes:** We may adjust subscription prices or included credit allocations (for example, to reflect changes in underlying AI provider or cloud infrastructure costs) by giving at least **30 days' advance notice** via email or in-app notice before changes take effect on an existing subscriber's next billing cycle. You may cancel before the effective date if you do not agree. Credit consumption varies by AI model and task complexity, and credit rates per model may be updated as upstream provider costs change.
- **Refunds:** Refund requests and cancellations are governed by our [Refund Policy](page.html?md=refund) and Paddle's Buyer Terms.

## 3. No Warranties ("As Is") and Beta Features

THE SERVICE IS PROVIDED **"AS IS"** AND **"AS AVAILABLE"**, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, ACCURACY, RELIABILITY, SECURITY, OR NON-INFRINGEMENT.

**Beta, Preview, and Early Access Features:** Features labeled "Beta," "Preview," "Experimental," or "Early Access" (including early-access team features) are provided solely for evaluation purposes, without any warranty, service-level commitment, or liability of any kind. We may modify, restrict, or discontinue such features at any time without notice.

## 4. Autonomous Agent Actions, Code Execution, and User Responsibility

rolv uses AI models and automated, agentic code execution that can produce inaccurate, incomplete, vulnerable, or destructive code, commands, analyses, or interpretations. **You are solely responsible for every action taken by an AI agent on your behalf through the Service**, including generating, modifying, or deleting code or files, executing shell or terminal commands, installing packages, invoking tools or MCP servers, making network or API calls, and dispatching local or remote SSH/HPC jobs.

- **Auto-Execution and Confirmation Prompts:** If you enable auto-approval, unattended execution, or bypass confirmation prompts, you assume 100% of all operational, security, data-loss, system-damage, and financial risks resulting from automated execution.
- **Prompt Injection and Untrusted Inputs:** You acknowledge that AI agents processing untrusted inputs — including external files, datasets, PDFs, repositories, web pages, emails, or third-party recipes — may be manipulated through prompt injection or adversarial content into performing unintended or harmful actions. You are solely responsible for isolating untrusted inputs and reviewing actions before execution.
- **Backups, Sandboxing, and Credentials:** You are solely responsible for maintaining backups of all files and data before running workflows, configuring least-privilege directory, SSH, HPC, and cloud permissions, and safeguarding API keys, tokens, and secrets. Do not point the Service or its agents at unbacked-up data, critical production systems, or systems you are not authorized to access.
- **Review and Scientific Verification:** You must independently review, test, and verify all generated scripts, commands, statistical methods, citations, and scientific interpretations before relying on, sharing, or publishing them.
- **No Professional Advice, High-Risk Use, and Regulated Data:** rolv is **not** a medical device and does **not** provide medical, clinical, diagnostic, legal, or other professional advice. You must **not** use the Service for unsupervised, high-risk, or safety-critical decisions or operations — including clinical diagnosis or treatment, direct patient care, critical infrastructure, or autonomous control of physical or laboratory hardware — where an error could cause harm. You must not submit Protected Health Information (PHI) or other regulated personal data to any cloud feature of the Service unless lawfully authorized and properly de-identified; **rolv technologies LLC** is not a HIPAA Business Associate and does not enter into HIPAA compliance obligations unless covered by a separate, mutually executed Business Associate Agreement (BAA).

You are also solely responsible for ensuring your use complies with all applicable laws, institutional and HPC policies, and data-privacy regulations (including HIPAA and GDPR, where applicable).

## 5. Community Recipes, Shared Workflows, and MCP Integrations

- **Third-Party and Community Recipes:** Recipes in the Cloud Recipe Library or shared by other users are third-party content provided **"AS IS"**. Any "reviewed," "approved," or community rating status reflects peer feedback only and is **not** a security audit, endorsement, warranty, or guarantee of safety, legality, or scientific validity. You must inspect recipe code, dependencies, and environment definitions before running them.
- **Publishing and Sharing:** By publishing a recipe to the public Cloud Recipe Library or sharing it in a team workspace, you represent and warrant that it does not contain malware, hardcoded credentials or secrets, raw regulated or personal data, or material that infringes any third-party rights. You retain ownership of your original recipes and grant **rolv technologies LLC** a limited, worldwide, non-exclusive license to host, index, embed, display, and distribute them solely in accordance with your chosen visibility (public or team).
- **MCP Integrations:** rolv includes local and external Model Context Protocol (MCP) integrations that allow you to connect external AI clients (such as Claude or Codex) or third-party MCP servers and tools. You use MCP integrations strictly at your own risk. **rolv technologies LLC** does not control and is not liable for any actions, data access, or side effects initiated by external AI clients or third-party MCP tools.

## 6. AI Outputs and Intellectual Property

As between you and **rolv technologies LLC**, you retain ownership of your local data, original code, and generated outputs. Because AI models are probabilistic, outputs may be similar or identical to outputs generated for other users, and may incorporate patterns derived from public code or data. **rolv technologies LLC** makes no representation or warranty regarding uniqueness, copyrightability, or non-infringement of AI-generated outputs or third-party recipes, and provides **no intellectual property indemnification** of any kind.

## 7. Third-Party Open-Source Software, AI Providers, and Remote Infrastructure

rolv integrates with and invokes third-party open-source tools and packages (including Python, R, Conda/Mamba, and scientific libraries), third-party AI model providers (including Bring Your Own Key APIs and local Ollama runtimes), and user-configured remote infrastructure (such as SSH, HPC, or cloud servers). Your use of any third-party software, models, or servers is governed by their respective licenses and terms. **rolv technologies LLC** does not control and is not responsible or liable for defects, security vulnerabilities, licensing obligations, data loss, security incidents, outages, downtime, or third-party API, cloud, or HPC compute charges and overages arising from third-party software, models, or remote servers.

## 8. Limitation of Liability

TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, IN NO EVENT SHALL **rolv technologies LLC**, ITS OFFICERS, DIRECTORS, EMPLOYEES, CONTRIBUTORS, MAINTAINERS, OR AFFILIATES BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, EXEMPLARY, OR PUNITIVE DAMAGES WHATSOEVER — INCLUDING LOSS OR CORRUPTION OF DATA, FILE DELETION, SYSTEM OR HARDWARE DAMAGE, LOSS OF PROFITS OR RESEARCH, COMPUTE OR API CHARGES, SECURITY INCIDENTS, OR SCIENTIFIC, CLINICAL, OR BUSINESS DECISIONS — ARISING OUT OF OR RELATED TO YOUR USE OF OR INABILITY TO USE THE SERVICE, INCLUDING AUTONOMOUS OR AUTO-APPROVED AGENT ACTIONS, PROMPT INJECTION, THIRD-PARTY RECIPES, OR MCP TOOLS, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.

TO THE EXTENT ANY JURISDICTION DOES NOT ALLOW THE COMPLETE EXCLUSION OF DIRECT DAMAGES OR CERTAIN LIMITATIONS OF LIABILITY, **rolv technologies LLC**'S TOTAL AGGREGATE LIABILITY ARISING OUT OF OR RELATING TO THE SERVICE SHALL NOT EXCEED THE GREATER OF (A) THE TOTAL FEES YOU PAID TO US FOR THE SERVICE IN THE TWELVE (12) MONTHS PRECEDING THE EVENT GIVING RISE TO LIABILITY, OR (B) ONE HUNDRED U.S. DOLLARS ($100 USD).

THESE DISCLAIMERS AND LIMITATIONS OF LIABILITY ARE AN ESSENTIAL BASIS OF THE BARGAIN BETWEEN YOU AND **rolv technologies LLC**, AND APPLY EVEN IF ANY LIMITED REMEDY FAILS OF ITS ESSENTIAL PURPOSE.

## 9. Indemnification

To the maximum extent permitted by applicable law, you agree to defend, indemnify, and hold harmless **rolv technologies LLC**, its officers, directors, employees, contributors, maintainers, and affiliates from and against any and all third-party claims, demands, liabilities, damages, judgments, fines, losses, costs, and expenses (including reasonable attorneys' fees) arising out of or relating to:

1. Your access to or use of the Service, or any AI agent action, command, or workflow executed under your account or on your local or remote systems;
2. Any code, scripts, recipes, analyses, or outputs you execute, deploy, publish, share, or rely upon;
3. Your violation of these Terms, any applicable law or regulation, institutional or HPC policy, privacy or data-protection law (including HIPAA or GDPR), or any third-party intellectual property or privacy right; or
4. Any third-party recipes, MCP tools, credentials, datasets, or remote servers you connect to or process with the Service.

## 10. Accounts and Acceptable Use

You are responsible for maintaining the security of your account and any third-party API keys you configure. You must not:

- Use rolv or its AI agents to gain unauthorized access to any computer, network, repository, cluster, or data, or to develop, deploy, or facilitate malware, exploits, or attacks;
- Abuse, overload, reverse-engineer, scrape, or attempt to bypass usage limits, security controls, or confirmation safeguards on the Service or our cloud gateway; or
- Use the Service in violation of applicable law or third-party terms.

We may suspend or terminate access at our discretion for violations of these Terms or risk to the Service or others.

## 11. Changes to These Terms

We may update these Terms at any time by posting a revised version on this page. Continued use of the Service after changes constitutes acceptance of the updated Terms.

## 12. Governing Law, Severability, and Survival

These Terms are governed by the laws of the State of Delaware, United States, without regard to conflict-of-law principles, except where mandatory local consumer protection laws provide non-waivable rights. If any provision of these Terms is found unenforceable or invalid, the remaining provisions will remain in full force and effect. Sections 3 through 9 and Section 12 survive any expiration or termination of your account or use of the Service.

## 13. Contact

Questions about these Terms can be sent to [hello@rolv.io](mailto:hello@rolv.io).
