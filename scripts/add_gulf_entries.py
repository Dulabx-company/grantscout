#!/usr/bin/env python3
"""Add 10+ new Gulf funding sources to GrantScout data."""

import json
from pathlib import Path

DATA_DIR = Path("/home/hermes/work/grantscout/data/gulf")

new_entries = [
    {
        "id": "kfas-applied-research-grant",
        "title": "KFAS Applied Research Grant",
        "funder": "Kuwait Foundation for the Advancement of Sciences (KFAS)",
        "region": "Kuwait",
        "sectors": ["health", "STEAM education", "energy", "environment", "food & water security", "future economies"],
        "deadline": "2026-12-15",
        "url": "https://www.kfas.org.kw/research/grants/Applied-Research-Grants",
        "summary": "Non-dilutive applied research grant for innovation creating practical solutions. Funded by private-sector shareholding companies at 1% of annual profits. Open to researchers at research & higher-education, public/governmental and not-for-profit institutions in Kuwait.",
        "source": "curated"
    },
    {
        "id": "kfas-young-researcher-grant",
        "title": "KFAS Young Researcher Grant",
        "funder": "Kuwait Foundation for the Advancement of Sciences (KFAS)",
        "region": "Kuwait",
        "sectors": ["health", "STEAM education", "energy", "environment", "food & water security", "future economies"],
        "deadline": "2026-12-15",
        "url": "https://www.kfas.org.kw/research/grants/Young-Researcher-Grants",
        "summary": "Non-dilutive research grant for students, working professionals and researchers under 33 without PhD who lead applied or fundamental research projects, hosted at a local research or academic institution in Kuwait.",
        "source": "curated"
    },
    {
        "id": "nbk-foundher-program",
        "title": "NBK FoundHER Program",
        "funder": "National Bank of Kuwait (NBK)",
        "region": "Kuwait",
        "sectors": ["women entrepreneurship", "business development", "financial inclusion"],
        "deadline": "rolling",
        "url": "https://www.nbk.com/sustainability-approach/investing-in-our-communities.html",
        "summary": "Flagship women-entrepreneurship programme providing access to financial grants, practical business training, mentorship and a supportive network of experts and peers for women founders or co-founders with at least 50% ownership.",
        "source": "curated"
    },
    {
        "id": "tamkeen-bahrain",
        "title": "Tamkeen (Bahrain Labour Fund)",
        "funder": "Labour Fund (Tamkeen), Kingdom of Bahrain",
        "region": "Bahrain",
        "sectors": ["enterprise support", "co-matching grants", "bank financing", "wage support", "training", "employment"],
        "deadline": "rolling",
        "url": "https://tamkeen.bh/en/about-us",
        "summary": "Bahrain's Labour Fund since 2006 providing enterprise support from co-matching grants to bank financing, plus employment, wage-support and training programmes. Supported 52,900+ opportunities in 2025. For Bahraini entrepreneurs and private sector companies.",
        "source": "curated"
    },
    {
        "id": "tamkeen-mashroo3i",
        "title": "Tamkeen Mashroo3i (Young Entrepreneur Program)",
        "funder": "Labour Fund (Tamkeen), Kingdom of Bahrain",
        "region": "Bahrain",
        "sectors": ["entrepreneurship", "mentorship", "startup grants", "high-potential sectors"],
        "deadline": "rolling",
        "url": "https://tamkeen.bh/en/mashroo3i-announcement",
        "summary": "Tamkeen programme for Bahraini nationals 18+ with a business idea or idea/early-stage start-up: intensive mentorship and financial grants for finalists to turn ideas into real businesses. Open to all sectors with focus on high-potential sectors.",
        "source": "curated"
    },
    {
        "id": "qfth-fintech-development-grant",
        "title": "FinTech Development Grant (QFTH)",
        "funder": "Qatar Development Bank (QDB) / Qatar FinTech Hub (QFTH)",
        "region": "Qatar",
        "sectors": ["fintech", "financial technology", "regulatory readiness", "market deployment"],
        "deadline": "rolling",
        "url": "https://forms.qdb.qa/fdg",
        "summary": "Milestone-linked co-funding of up to QAR 1.5M per company from Qatar Central Bank through QFTH for FinTech companies working towards regulatory and market readiness. No equity — co-funding, not an investment.",
        "source": "curated"
    },
    {
        "id": "qf-rdi-innovation-coupon",
        "title": "Innovation Coupon (Qatar Foundation RDI)",
        "funder": "Qatar Foundation Research, Development and Innovation (RDI)",
        "region": "Qatar",
        "sectors": ["proof of concept", "idea development", "path to market", "innovation"],
        "deadline": "rolling",
        "url": "https://www.qf.org.qa/innovation-coupon",
        "summary": "Three-tier grant from Qatar Foundation RDI: Tier 1 up to QAR 50K for individuals with an idea (proof of concept); Tier 2 up to QAR 100K for individuals/startups/SMEs (25% matching); Tier 3 up to QAR 200K for demo product (50% matching). For Qatar-based startups/SMEs (20%+ Qatari-owned) and Qatari/resident individuals.",
        "source": "curated"
    },
    {
        "id": "mada-innovation-award",
        "title": "Mada Innovation Award",
        "funder": "Mada – Qatar Assistive Technology Center",
        "region": "Qatar",
        "sectors": ["digital accessibility", "assistive technology", "AI", "Arabic language support"],
        "deadline": "2026-06-20",
        "url": "https://award.mada.org.qa/en/about-the-award/",
        "summary": "Annual award for digital-accessibility and assistive-technology solutions that support Arabic, with AI components preferred. QAR 120,000 per winner across three grant categories (Grand Impact, Scaling Innovation, Emerging Innovation). For companies and startups only.",
        "source": "curated"
    },
    {
        "id": "qasip-qatar-spain-innovation",
        "title": "Qatar–Spain Innovation Program (QASIP)",
        "funder": "Qatar Research, Development and Innovation (QRDI) Council & Spain's CDTI",
        "region": "Qatar",
        "sectors": ["bilateral R&D", "international collaboration", "innovation", "joint projects"],
        "deadline": "rolling",
        "url": "https://innolight.qrdi.org.qa/en/opportunities/p/30",
        "summary": "Joint call by QRDI Council and Spain's CDTI for bilateral Qatar–Spain R&D projects. Co-funding up to QAR 1.5M over 1–3 years. Qatari awardee receives non-dilutive grant from QRDI, Spanish partner funded by CDTI. R&D work must take place in both countries.",
        "source": "curated"
    },
    {
        "id": "ewc-monshaat-gen",
        "title": "Entrepreneurship World Cup (EWC) — Monsha'at × GEN",
        "funder": "Monsha'at (Saudi SME Authority) & Global Entrepreneurship Network (GEN)",
        "region": "Saudi Arabia",
        "sectors": ["startup competition", "AI", "smart manufacturing", "mobility", "energy", "water", "sustainable systems", "gaming", "immersive tech"],
        "deadline": "2027-05-31",
        "url": "https://entrepreneurshipworldcup.com/",
        "summary": "Global startup competition co-hosted by Monsha'at and GEN. USD 1M in equity-free cash prizes across Idea, Early, Growth, and AI tracks. Top 100 finalists receive mentorship, investor networking, and all-expenses-paid trip to Global Finals in Riyadh (November 2027). No application fee.",
        "source": "curated"
    },
    {
        "id": "misk-foundation-challenge-for-change",
        "title": "Misk Foundation Challenge for Change",
        "funder": "Mohammed bin Salman Foundation (Misk)",
        "region": "Saudi Arabia",
        "sectors": ["technology", "health & wellbeing", "environment", "youth empowerment", "non-profit", "social business"],
        "deadline": "2027-04-04",
        "url": "https://misk.org.sa/",
        "summary": "SAR 1M grant to one winner in each of three tracks (technology, health & wellbeing, environment) for Saudi-based non-profits and social businesses under 5 years old with >50% youth beneficiaries and at least one completed pilot. Next round opens 30 Nov 2026.",
        "source": "curated"
    },
    {
        "id": "rdia-saudi-innovation-grants",
        "title": "RDIA Saudi Innovation Grants Program",
        "funder": "Research, Development and Innovation Authority (RDIA)",
        "region": "Saudi Arabia",
        "sectors": ["health and wellness", "sustainable environment", "energy and industrial leadership", "economies of the future", "smart cities", "space technologies", "advanced digital technologies"],
        "deadline": "rolling",
        "url": "https://rdia.gov.sa/",
        "summary": "National RDI funding across four priorities. Saudi Innovation Grants Program funds SMEs and academic entrepreneurs in two stages: proof of concept (6–12 months) and proof of value (18–24 months). Up to SAR 4M per project. No equity — grants without giving up ownership or IP rights.",
        "source": "curated"
    },
    {
        "id": "dubai-chamber-create-ai-agents",
        "title": "Create AI Agents Championship (Dubai Chamber of Digital Economy)",
        "funder": "Dubai Chamber of Digital Economy",
        "region": "UAE",
        "sectors": ["AI agents", "artificial intelligence", "startup competition", "AI infrastructure", "smart manufacturing", "mobility", "energy", "gaming"],
        "deadline": "2027-01-31",
        "url": "https://www.dubaichamberdigital.com/en/create-ai-agents",
        "summary": "Championship for building AI Agents with four categories (Best Societal, Personal, Business, Youth AI Agent). USD 150K grant per category winner (USD 750K total). Open to UAE residents and international participants interested in expanding into the region. Registration opened Oct 2026, closes Jan 2027.",
        "source": "curated"
    },
    {
        "id": "zayed-sustainability-prize",
        "title": "Zayed Sustainability Prize",
        "funder": "Zayed Sustainability Prize Foundation",
        "region": "UAE",
        "sectors": ["health", "food", "energy", "water", "climate action", "sustainability"],
        "deadline": "rolling",
        "url": "https://zayedsustainabilityprize.com/",
        "summary": "UAE's global sustainability award across six categories. US $1M for organisational category winners; US $100K for organisational finalists. For nonprofits and SMEs with impact on the ground. Annual cycle: submissions Jan–Jun, finalists Sep, awards Jan.",
        "source": "curated"
    },
    {
        "id": "mbzuai-iec-incubation",
        "title": "MBZUAI Incubation and Entrepreneurship Center (IEC)",
        "funder": "Mohamed bin Zayed University of Artificial Intelligence (MBZUAI)",
        "region": "UAE",
        "sectors": ["artificial intelligence", "AI startup incubation", "early-stage development", "university entrepreneurship"],
        "deadline": "rolling",
        "url": "https://mbzuai.ac.ae/iec/",
        "summary": "AI startup incubator at MBZUAI Abu Dhabi for faculty, researchers, engineers and students. Structured programmes, grant for early-stage development, mentor network of faculty and industry practitioners, year-round events and workshops. Grant applications through pre-screening and grant committee.",
        "source": "curated"
    }
]

added = 0
for entry in new_entries:
    filepath = DATA_DIR / f"{entry['id']}.json"
    if filepath.exists():
        print(f"SKIP (exists): {entry['id']}")
        continue
    with filepath.open("w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, separators=(",", ":"))
    print(f"ADDED: {entry['id']}")
    added += 1

print(f"\nTotal added: {added}")
