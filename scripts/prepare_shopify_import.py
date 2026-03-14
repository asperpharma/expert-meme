#!/usr/bin/env python3
"""
prepare_shopify_import.py
─────────────────────────
Pandas-based utility to prepare and format a large dataset of dermo-cosmetic
and pharmacy products for a Shopify CSV import.

Handles up to 10,000 product rows and maps incoming columns to the standard
Shopify product CSV headers.

Usage:
    python scripts/prepare_shopify_import.py                  # process sample data
    python scripts/prepare_shopify_import.py --input data.csv # process a real file
    python scripts/prepare_shopify_import.py --output out.csv # custom output path
    python scripts/prepare_shopify_import.py --dry-run        # validate without saving

Shopify import docs:
    https://help.shopify.com/en/manual/products/import-export/import-products
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Union

import pandas as pd


# ─── Shopify required / standard column names ────────────────────────────────

SHOPIFY_COLUMNS = [
    "Handle",
    "Title",
    "Body (HTML)",
    "Vendor",
    "Type",
    "Tags",
    "Published",
    "Option1 Name",
    "Option1 Value",
    "Variant SKU",
    "Variant Price",
    "Variant Compare At Price",
    "Variant Inventory Qty",
    "Variant Inventory Policy",
    "Variant Fulfillment Service",
    "Variant Requires Shipping",
    "Variant Taxable",
    "Image Src",
    "Image Alt Text",
    "SEO Title",
    "SEO Description",
]


# ─── Mock dataset: realistic dermo-cosmetic / pharmacy products ───────────────

MOCK_PRODUCTS: list[dict] = [
    # La Roche-Posay
    {
        "product_name": "Toleriane Hydrating Gentle Cleanser",
        "brand": "La Roche-Posay",
        "category": "Cleanser",
        "description": "Gentle, soap-free face wash for sensitive skin. Formulated with prebiotic thermal water, niacinamide, and ceramides to hydrate while cleansing. Dermatologist-tested.",
        "price": 18.99,
        "compare_at_price": 22.99,
        "sku": "LRP-CLEAN-001",
        "stock": 150,
        "option": "200 mL",
        "tags": "cleanser,sensitive,hydration,ceramides,dermat-tested",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/lrp-toleriane-cleanser.jpg",
    },
    {
        "product_name": "Toleriane Ultra Moisturizer",
        "brand": "La Roche-Posay",
        "category": "Moisturizer",
        "description": "Ultra-soothing repair moisturizer for hypersensitive and allergy-prone skin. Contains neurosensine and thermal spring water. Allergy-tested, fragrance-free.",
        "price": 29.99,
        "compare_at_price": 34.99,
        "sku": "LRP-MOIST-002",
        "stock": 120,
        "option": "40 mL",
        "tags": "moisturizer,ultra-sensitive,repair,fragrance-free,allergy-tested",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/lrp-toleriane-ultra.jpg",
    },
    {
        "product_name": "Anthelios UV-Age Daily SPF 50+ Tinted",
        "brand": "La Roche-Posay",
        "category": "Sun Protection",
        "description": "Anti-UV aging daily fluid with MEXORYL 400 technology. Broad-spectrum UVA/UVB protection. Water-resistant. Suitable for sensitive skin.",
        "price": 34.50,
        "compare_at_price": 40.00,
        "sku": "LRP-SUN-003",
        "stock": 200,
        "option": "40 mL",
        "tags": "sunscreen,spf50,anti-aging,tinted,water-resistant,broad-spectrum",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/lrp-anthelios-uv-age.jpg",
    },
    {
        "product_name": "Effaclar Duo+ Acne Treatment",
        "brand": "La Roche-Posay",
        "category": "Acne Treatment",
        "description": "Dual-action anti-blemish moisturizer. Targets persistent acne, blackheads, and post-acne marks. With niacinamide and LHA for gentle exfoliation.",
        "price": 32.00,
        "compare_at_price": 38.00,
        "sku": "LRP-ACNE-004",
        "stock": 90,
        "option": "40 mL",
        "tags": "acne,blemish,niacinamide,LHA,oily-skin,non-comedogenic",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/lrp-effaclar-duo.jpg",
    },
    # Vichy
    {
        "product_name": "Minéral 89 Hyaluronic Acid Booster",
        "brand": "Vichy",
        "category": "Serum",
        "description": "Skin-fortifying daily booster with 89% Vichy mineralizing thermal water and 11% pure hyaluronic acid complex. Strengthens skin barrier. Suitable for all skin types.",
        "price": 35.00,
        "compare_at_price": 42.00,
        "sku": "VCH-SER-001",
        "stock": 180,
        "option": "50 mL",
        "tags": "serum,hyaluronic-acid,booster,barrier,all-skin-types",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/vichy-mineral89.jpg",
    },
    {
        "product_name": "Capital Soleil UV-Age Daily SPF 50+",
        "brand": "Vichy",
        "category": "Sun Protection",
        "description": "Anti-UV aging fluid with exclusive Mexoryl 400 that neutralises the longest UVA rays. Ultra-light texture. 15% Vichy volcanic water. Reduces long-term UV-induced skin aging.",
        "price": 36.00,
        "compare_at_price": 42.00,
        "sku": "VCH-SUN-002",
        "stock": 210,
        "option": "40 mL",
        "tags": "sunscreen,spf50,anti-aging,UVA,lightweight,mexoryl",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/vichy-capital-soleil.jpg",
    },
    {
        "product_name": "Normaderm Phytosolution Double-Correction Daily Care",
        "brand": "Vichy",
        "category": "Moisturizer",
        "description": "Dual-action moisturizer for acne-prone, oily skin. Salicylic acid for blemishes plus pro-lasting hydration. 24h hydration with 0% fragrance.",
        "price": 28.00,
        "compare_at_price": 34.00,
        "sku": "VCH-MOIST-003",
        "stock": 130,
        "option": "50 mL",
        "tags": "acne-prone,oily,salicylic-acid,moisturizer,fragrance-free",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/vichy-normaderm.jpg",
    },
    {
        "product_name": "LiftActiv Peptide-C Ampoules",
        "brand": "Vichy",
        "category": "Anti-Aging",
        "description": "Intensive anti-aging ampoule treatment with 15% pure vitamin C and peptides. Boosts radiance and visibly reduces wrinkles in 10 days.",
        "price": 48.00,
        "compare_at_price": 56.00,
        "sku": "VCH-AAGE-004",
        "stock": 75,
        "option": "10 x 1.8 mL",
        "tags": "anti-aging,vitamin-c,peptides,radiance,ampoules,treatment",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/vichy-liftactiv-ampoules.jpg",
    },
    # Eucerin
    {
        "product_name": "Sun Hydro Protect Ultra-Light Fluid SPF 50+",
        "brand": "Eucerin",
        "category": "Sun Protection",
        "description": "Ultra-light sunscreen fluid with Hydro Skin Technology. Provides very high UVA/UVB protection while maintaining skin hydration. Non-greasy finish. Water-resistant 80 min.",
        "price": 30.00,
        "compare_at_price": 36.00,
        "sku": "EUC-SUN-001",
        "stock": 165,
        "option": "50 mL",
        "tags": "sunscreen,spf50,hydration,ultra-light,water-resistant,UVA,UVB",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/eucerin-sun-hydro.jpg",
    },
    {
        "product_name": "Hyaluron-Filler 3x Effect Serum",
        "brand": "Eucerin",
        "category": "Anti-Aging",
        "description": "Triple-action anti-wrinkle serum that visibly reduces, fills, and prevents wrinkles. Clinically proven. Contains low, medium, and high molecular weight hyaluronic acid.",
        "price": 42.00,
        "compare_at_price": 50.00,
        "sku": "EUC-SER-002",
        "stock": 95,
        "option": "30 mL",
        "tags": "anti-aging,hyaluronic-acid,serum,wrinkle-filler,clinically-proven",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/eucerin-hyaluron-serum.jpg",
    },
    {
        "product_name": "UreaRepair Original Lotion 10% Urea",
        "brand": "Eucerin",
        "category": "Body Care",
        "description": "Intensive repair body lotion for very dry, rough, flaky skin. 10% medical-grade urea deeply moisturizes and smooths skin. Long-lasting 48-hour hydration.",
        "price": 20.00,
        "compare_at_price": 24.00,
        "sku": "EUC-BODY-003",
        "stock": 220,
        "option": "400 mL",
        "tags": "body-lotion,urea,dry-skin,repair,48h-hydration,dermat-tested",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/eucerin-urea-lotion.jpg",
    },
    # Bioderma
    {
        "product_name": "Sensibio H2O Micellar Water",
        "brand": "Bioderma",
        "category": "Micellar Water",
        "description": "World's number-one micellar water for sensitive skin. Gently removes make-up and impurities. Soothes and respects the skin's natural balance. No rinse needed.",
        "price": 18.00,
        "compare_at_price": 22.00,
        "sku": "BDM-MICE-001",
        "stock": 300,
        "option": "500 mL",
        "tags": "micellar-water,sensitive,makeup-remover,no-rinse,bestseller",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/bioderma-sensibio-h2o.jpg",
    },
    {
        "product_name": "Sensibio AR Anti-Redness Cream SPF 30",
        "brand": "Bioderma",
        "category": "Redness Relief",
        "description": "Daily care cream specifically designed for redness-prone skin and rosacea. Green-tinted formula neutralizes redness. Broad-spectrum SPF 30.",
        "price": 27.00,
        "compare_at_price": 32.00,
        "sku": "BDM-RED-002",
        "stock": 80,
        "option": "40 mL",
        "tags": "redness,rosacea,spf30,green-tinted,anti-redness,sensitive",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/bioderma-sensibio-ar.jpg",
    },
    {
        "product_name": "Atoderm Intensive Baume Ultra-Soothing",
        "brand": "Bioderma",
        "category": "Body Care",
        "description": "Ultra-soothing balm for very dry, atopic, and irritated skin. Restores the skin barrier. Contains Vitamin PP and zinc gluconate. Clinically tested.",
        "price": 22.00,
        "compare_at_price": 27.00,
        "sku": "BDM-BODY-003",
        "stock": 110,
        "option": "200 mL",
        "tags": "atopic,dry-skin,eczema,soothing,barrier-repair,zinc",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/bioderma-atoderm-baume.jpg",
    },
    # CeraVe
    {
        "product_name": "Moisturizing Cream",
        "brand": "CeraVe",
        "category": "Moisturizer",
        "description": "Daily face and body moisturizing cream developed with dermatologists. With 3 essential ceramides and hyaluronic acid. 24-hour hydration. Non-comedogenic and fragrance-free.",
        "price": 22.00,
        "compare_at_price": 26.00,
        "sku": "CVE-MOIST-001",
        "stock": 250,
        "option": "340 g",
        "tags": "moisturizer,ceramides,hyaluronic-acid,24h,non-comedogenic,fragrance-free",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/cerave-moisturizing-cream.jpg",
    },
    {
        "product_name": "Foaming Facial Cleanser",
        "brand": "CeraVe",
        "category": "Cleanser",
        "description": "Gentle foaming face wash for normal to oily skin. Removes excess oil without stripping the skin. Contains niacinamide and ceramides. Fragrance-free.",
        "price": 16.00,
        "compare_at_price": 19.00,
        "sku": "CVE-CLEAN-002",
        "stock": 280,
        "option": "236 mL",
        "tags": "cleanser,foaming,oily-skin,niacinamide,ceramides,fragrance-free",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/cerave-foaming-cleanser.jpg",
    },
    {
        "product_name": "Resurfacing Retinol Serum",
        "brand": "CeraVe",
        "category": "Anti-Aging",
        "description": "Anti-aging retinol serum with encapsulated retinol and niacinamide. Smoothes skin texture and refines pores. Formulated with ceramides for barrier support.",
        "price": 26.00,
        "compare_at_price": 32.00,
        "sku": "CVE-SER-003",
        "stock": 100,
        "option": "30 mL",
        "tags": "retinol,anti-aging,serum,niacinamide,ceramides,pores",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/cerave-retinol-serum.jpg",
    },
    # Avène
    {
        "product_name": "Thermal Spring Water Spray",
        "brand": "Avène",
        "category": "Treatment",
        "description": "Pure thermal spring water spray with unique soothing, anti-irritating, and softening properties. Instantly soothes, reduces redness, and refreshes skin.",
        "price": 14.00,
        "compare_at_price": 17.00,
        "sku": "AVN-SPRAY-001",
        "stock": 350,
        "option": "150 mL",
        "tags": "thermal-water,soothing,anti-irritating,spray,sensitive,redness",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/avene-thermal-water.jpg",
    },
    {
        "product_name": "Cicalfate+ Restorative Protective Cream",
        "brand": "Avène",
        "category": "Treatment",
        "description": "Skin repair barrier cream that protects and repairs irritated and damaged skin. Antibacterial action. Copper-zinc sulfate complex. For post-procedure skin.",
        "price": 25.00,
        "compare_at_price": 30.00,
        "sku": "AVN-REPAIR-002",
        "stock": 95,
        "option": "40 mL",
        "tags": "repair,barrier,cicalfate,post-procedure,irritated-skin,antibacterial",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/avene-cicalfate.jpg",
    },
    # ISDIN
    {
        "product_name": "Eryfotona Actinica Ultralight Emulsion SPF 50+",
        "brand": "ISDIN",
        "category": "Sun Protection",
        "description": "Photoprotective emulsion that repairs past sun damage with DNA repairsomes and Photolyase enzyme. Ultra-light texture with antioxidant vitamin E. Daily UV protection.",
        "price": 52.00,
        "compare_at_price": 62.00,
        "sku": "ISD-SUN-001",
        "stock": 60,
        "option": "50 mL",
        "tags": "sunscreen,spf50,dna-repair,photolyase,antioxidant,actinic-keratosis",
        "image_url": "https://cdn.shopify.com/s/files/1/0000/isdin-eryfotona.jpg",
    },
]


# ─── Helper functions ─────────────────────────────────────────────────────────


def slugify(text: str) -> str:
    """Convert a product title to a URL-safe Shopify handle."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = text.strip("-")
    return text


def build_body_html(description: str) -> str:
    """Wrap a plain-text description in a minimal HTML paragraph."""
    escaped = description.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"<p>{escaped}</p>"


def clean_price(value: Union[float, int, str, None]) -> str:
    """Normalise price to a two-decimal string, e.g. '18.99'."""
    try:
        return f"{float(value):.2f}"
    except (ValueError, TypeError):
        return ""


def map_to_shopify(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map a raw products DataFrame to Shopify import columns.

    Expected input columns (flexible naming handled):
        - product_name / title / name
        - brand / vendor / manufacturer
        - category / type / product_type
        - description / body / body_html
        - price / variant_price
        - compare_at_price / compare_price / original_price
        - sku / variant_sku
        - stock / qty / quantity / inventory_qty
        - option / option1_value / size / volume
        - tags
        - image_url / image_src

    Returns a DataFrame with standard Shopify columns ready for CSV export.
    """
    # ── Normalise incoming column names (lowercase, strip whitespace) ──────
    df = df.copy()
    df.columns = [c.lower().strip().replace(" ", "_") for c in df.columns]

    def col(df: pd.DataFrame, *candidates: str, default="") -> pd.Series:
        """Return first matching column or a default-filled series."""
        for name in candidates:
            if name in df.columns:
                return df[name]
        return pd.Series([default] * len(df), index=df.index)

    title_series = col(df, "product_name", "title", "name")
    vendor_series = col(df, "brand", "vendor", "manufacturer")
    ptype_series = col(df, "category", "type", "product_type")
    body_series = col(df, "description", "body", "body_html")
    price_series = col(df, "price", "variant_price")
    compare_series = col(df, "compare_at_price", "compare_price", "original_price")
    sku_series = col(df, "sku", "variant_sku")
    stock_series = col(df, "stock", "qty", "quantity", "inventory_qty", default=0)
    option_series = col(df, "option", "option1_value", "size", "volume", default="Default Title")
    tags_series = col(df, "tags")
    image_series = col(df, "image_url", "image_src")

    # ── Data cleaning ──────────────────────────────────────────────────────
    title_clean = title_series.astype(str).str.strip()
    vendor_clean = vendor_series.astype(str).str.strip()
    ptype_clean = ptype_series.astype(str).str.strip()
    body_clean = body_series.apply(
        lambda v: build_body_html(str(v).strip()) if str(v).strip() else ""
    )
    handles = title_clean.apply(slugify)
    price_clean = price_series.apply(clean_price)
    compare_clean = compare_series.apply(clean_price)
    sku_clean = sku_series.astype(str).str.strip()
    stock_clean = pd.to_numeric(stock_series, errors="coerce").fillna(0).astype(int)
    option_clean = option_series.astype(str).str.strip().replace("", "Default Title")
    tags_clean = tags_series.astype(str).str.strip()
    image_clean = image_series.astype(str).str.strip()
    seo_title = (vendor_clean + " " + title_clean).str.strip()
    seo_desc = body_series.apply(lambda v: str(v)[:160].strip() if v else "")

    shopify_df = pd.DataFrame(
        {
            "Handle": handles,
            "Title": title_clean,
            "Body (HTML)": body_clean,
            "Vendor": vendor_clean,
            "Type": ptype_clean,
            "Tags": tags_clean,
            "Published": "TRUE",
            "Option1 Name": "Size",
            "Option1 Value": option_clean,
            "Variant SKU": sku_clean,
            "Variant Price": price_clean,
            "Variant Compare At Price": compare_clean,
            "Variant Inventory Qty": stock_clean,
            "Variant Inventory Policy": "deny",
            "Variant Fulfillment Service": "manual",
            "Variant Requires Shipping": "TRUE",
            "Variant Taxable": "TRUE",
            "Image Src": image_clean,
            "Image Alt Text": title_clean + " - " + vendor_clean,
            "SEO Title": seo_title,
            "SEO Description": seo_desc,
        }
    )

    return shopify_df[SHOPIFY_COLUMNS]


def validate_shopify_df(df: pd.DataFrame) -> list[str]:
    """Return a list of validation warnings for the formatted DataFrame."""
    warnings: list[str] = []

    missing_handle = df["Handle"].eq("").sum()
    if missing_handle > 0:
        warnings.append(f"⚠  {missing_handle} row(s) have an empty Handle (required).")

    missing_title = df["Title"].eq("").sum()
    if missing_title > 0:
        warnings.append(f"⚠  {missing_title} row(s) have an empty Title (required).")

    missing_price = df["Variant Price"].eq("").sum()
    if missing_price > 0:
        warnings.append(f"⚠  {missing_price} row(s) have no Variant Price.")

    dup_handles = df["Handle"][df["Handle"].duplicated()].unique()
    if len(dup_handles) > 0:
        warnings.append(
            f"⚠  {len(dup_handles)} duplicate Handle(s) detected — ensure each product has a unique handle."
        )

    negative_stock = (pd.to_numeric(df["Variant Inventory Qty"], errors="coerce") < 0).sum()
    if negative_stock > 0:
        warnings.append(f"⚠  {negative_stock} row(s) have negative inventory quantity.")

    return warnings


def load_source_data(path: str | None) -> pd.DataFrame:
    """Load a CSV/Excel source file, or return the built-in mock dataset."""
    if path is None:
        print("ℹ  No --input file provided. Using built-in mock dataset.\n")
        return pd.DataFrame(MOCK_PRODUCTS)

    p = Path(path)
    if not p.exists():
        sys.exit(f"❌  Source file not found: {path}")

    suffix = p.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(p, dtype=str)
    elif suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(p, dtype=str)
    else:
        sys.exit(f"❌  Unsupported file format: {suffix}. Use .csv or .xlsx")

    print(f"✅  Loaded {len(df):,} rows from {p.name}\n")
    return df


# ─── Main entry point ─────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare dermo-cosmetic product data for Shopify CSV import."
    )
    parser.add_argument(
        "--input",
        metavar="FILE",
        help="Path to a CSV or XLSX file with raw product data. Defaults to built-in mock data.",
    )
    parser.add_argument(
        "--output",
        metavar="FILE",
        default="shopify_import.csv",
        help="Path for the output Shopify-ready CSV (default: shopify_import.csv).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and preview the output without saving to disk.",
    )
    args = parser.parse_args()

    # 1. Load data
    source_df = load_source_data(args.input)

    # Guard against extremely large datasets
    MAX_ROWS = 10_000
    if len(source_df) > MAX_ROWS:
        print(f"⚠  Dataset has {len(source_df):,} rows — processing first {MAX_ROWS:,}.")
        source_df = source_df.head(MAX_ROWS)

    # 2. Map to Shopify format
    shopify_df = map_to_shopify(source_df)
    print(f"✅  Mapped {len(shopify_df):,} product(s) to Shopify format.\n")

    # 3. Validate
    warnings = validate_shopify_df(shopify_df)
    if warnings:
        print("Validation warnings:")
        for w in warnings:
            print(f"  {w}")
        print()
    else:
        print("✅  Validation passed — no issues found.\n")

    # 4. Preview first 5 rows
    print("Preview (first 5 rows):")
    print(
        shopify_df[["Handle", "Title", "Vendor", "Variant Price", "Tags"]]
        .head(5)
        .to_string(index=False)
    )
    print()

    # 5. Save (unless dry-run)
    if args.dry_run:
        print("ℹ  Dry-run mode — no file written.")
    else:
        output_path = Path(args.output)
        shopify_df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"✅  Shopify CSV saved → {output_path.resolve()}")
        print(f"   {len(shopify_df):,} products · {output_path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
