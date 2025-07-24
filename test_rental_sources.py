#!/usr/bin/env python3
"""
Test Alternative Rental Data Sources
Test with: 1013 la vega st, waco, tx
"""

import asyncio
import aiohttp
import re
from playwright.async_api import async_playwright
import time

async def test_rentspyder(city_state):
    """Test RentSpyder for rental data"""
    print(f"\n🔍 Testing RentSpyder for: {city_state}")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # Try RentSpyder search
            url = "https://www.rentspyder.com/"
            await page.goto(url, timeout=30000)
            
            # Look for search functionality
            search_input = await page.query_selector('input[type="text"], input[placeholder*="search"], input[name*="search"]')
            
            if search_input:
                await search_input.fill("Waco, TX")
                await page.keyboard.press('Enter')
                await page.wait_for_timeout(3000)
                
                content = await page.content()
                rent_matches = re.findall(r'\$[\d,]+', content)
                
                print(f"✅ RentSpyder: Found {len(rent_matches)} price matches")
                if rent_matches:
                    print(f"   Sample prices: {rent_matches[:5]}")
                else:
                    print("   No rental prices found")
                    
            else:
                print("❌ RentSpyder: No search input found")
                
            await browser.close()
            
    except Exception as e:
        print(f"❌ RentSpyder failed: {e}")

async def test_apartments_com(city_state):
    """Test Apartments.com for rental data"""
    print(f"\n🔍 Testing Apartments.com for: {city_state}")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # Try Apartments.com search
            url = "https://www.apartments.com/waco-tx/"
            await page.goto(url, timeout=30000)
            await page.wait_for_timeout(3000)
            
            content = await page.content()
            
            # Look for rental prices
            rent_matches = re.findall(r'\$[\d,]+(?:/mo)?', content)
            property_cards = await page.query_selector_all('[class*="property"], [class*="listing"], [class*="card"]')
            
            print(f"✅ Apartments.com: Found {len(rent_matches)} price matches, {len(property_cards)} property cards")
            if rent_matches:
                print(f"   Sample prices: {rent_matches[:10]}")
            
            await browser.close()
            
    except Exception as e:
        print(f"❌ Apartments.com failed: {e}")

async def test_rentberry(city_state):
    """Test RentBerry for rental data"""
    print(f"\n🔍 Testing RentBerry for: {city_state}")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # Try RentBerry search
            url = "https://rentberry.com/search/waco-tx"
            await page.goto(url, timeout=30000)
            await page.wait_for_timeout(5000)
            
            content = await page.content()
            rent_matches = re.findall(r'\$[\d,]+', content)
            
            print(f"✅ RentBerry: Found {len(rent_matches)} price matches")
            if rent_matches:
                print(f"   Sample prices: {rent_matches[:5]}")
                
            # Check if we got blocked
            if 'captcha' in content.lower() or 'blocked' in content.lower():
                print("⚠️  RentBerry: Possible blocking detected")
                
            await browser.close()
            
    except Exception as e:
        print(f"❌ RentBerry failed: {e}")

async def test_rentals_com(city_state):
    """Test Rentals.com for rental data"""
    print(f"\n🔍 Testing Rentals.com for: {city_state}")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            url = "https://www.rentals.com/texas/waco/"
            await page.goto(url, timeout=30000)
            await page.wait_for_timeout(3000)
            
            content = await page.content()
            rent_matches = re.findall(r'\$[\d,]+', content)
            
            print(f"✅ Rentals.com: Found {len(rent_matches)} price matches")
            if rent_matches:
                print(f"   Sample prices: {rent_matches[:5]}")
                
            await browser.close()
            
    except Exception as e:
        print(f"❌ Rentals.com failed: {e}")

async def test_padmapper(city_state):
    """Test PadMapper for rental data"""
    print(f"\n🔍 Testing PadMapper for: {city_state}")
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            url = "https://www.padmapper.com/apartments/waco-tx"
            await page.goto(url, timeout=30000)
            await page.wait_for_timeout(5000)
            
            content = await page.content()
            rent_matches = re.findall(r'\$[\d,]+', content)
            
            print(f"✅ PadMapper: Found {len(rent_matches)} price matches")
            if rent_matches:
                print(f"   Sample prices: {rent_matches[:5]}")
                
            await browser.close()
            
    except Exception as e:
        print(f"❌ PadMapper failed: {e}")

async def test_http_apis():
    """Test if any sites have accessible APIs"""
    print(f"\n🔍 Testing HTTP APIs...")
    
    apis_to_test = [
        "https://api.rentspyder.com/v1/search?location=waco,tx",
        "https://www.apartments.com/services/search/",
        "https://api.padmapper.com/search",
    ]
    
    async with aiohttp.ClientSession() as session:
        for api in apis_to_test:
            try:
                async with session.get(api, timeout=10) as response:
                    print(f"📡 {api}: Status {response.status}")
                    if response.status == 200:
                        text = await response.text()
                        if 'rent' in text.lower() or '$' in text:
                            print(f"   ✅ Contains rental data")
                        else:
                            print(f"   ❌ No rental data found")
                    else:
                        print(f"   ❌ HTTP {response.status}")
            except Exception as e:
                print(f"   ❌ Failed: {e}")

async def main():
    """Test all rental data sources for Waco, TX"""
    print("🏠 TESTING RENTAL DATA SOURCES")
    print("=" * 50)
    print("Test Location: Waco, TX (for 1013 la vega st)")
    print("=" * 50)
    
    start_time = time.time()
    city_state = "Waco, TX"
    
    # Test all sources
    await test_apartments_com(city_state)
    await test_rentals_com(city_state)
    await test_padmapper(city_state)
    await test_rentspyder(city_state)
    await test_rentberry(city_state)
    await test_http_apis()
    
    elapsed = time.time() - start_time
    print(f"\n" + "=" * 50)
    print(f"🎯 TESTING COMPLETE in {elapsed:.2f}s")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main()) 