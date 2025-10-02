"""
Enhanced Diagnostic tool - waits for dynamic content and takes screenshots
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os

def setup_driver():
    chrome_options = Options()
    # Run in visible mode
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--window-size=1920,1080')
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def scroll_page(driver):
    """Scroll down the page to trigger lazy loading"""
    print("📜 Scrolling page to load dynamic content...")
    
    for i in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/3 * {});".format(i+1))
        time.sleep(1)
    
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1)

def diagnose_restaurant_page(driver, url):
    """Load a restaurant page and show all links"""
    print(f"\n{'='*70}")
    print(f"ENHANCED DIAGNOSTIC - RESTAURANT PAGE")
    print('='*70)
    print(f"URL: {url}\n")
    
    driver.get(url)
    print("⏳ Initial page load...")
    time.sleep(3)
    
    # Take screenshot of initial load
    os.makedirs('seated_debug', exist_ok=True)
    driver.save_screenshot('seated_debug/screenshot_1_initial.png')
    print("📸 Screenshot 1 saved: screenshot_1_initial.png")
    
    # Scroll to load content
    scroll_page(driver)
    
    # Wait a bit more
    time.sleep(3)
    
    # Take another screenshot
    driver.save_screenshot('seated_debug/screenshot_2_after_scroll.png')
    print("📸 Screenshot 2 saved: screenshot_2_after_scroll.png")
    
    # Check what's actually on the page
    print("\n" + "="*70)
    print("PAGE CONTENT ANALYSIS")
    print("="*70)
    
    # Get page text
    try:
        body = driver.find_element(By.TAG_NAME, "body")
        page_text = body.text
        print(f"\n📝 Page text length: {len(page_text)} characters")
        print(f"\n📝 First 500 characters of page text:")
        print("-"*70)
        print(page_text[:500])
        print("-"*70)
    except:
        print("❌ Could not get page text")
    
    # Get all links
    all_links = driver.find_elements(By.TAG_NAME, "a")
    print(f"\n🔗 Total links found: {len(all_links)}")
    
    print("\n" + "="*70)
    print("ALL LINKS ON PAGE:")
    print("="*70)
    
    for idx, link in enumerate(all_links, 1):
        try:
            href = link.get_attribute('href')
            text = link.text.strip()[:50]  # First 50 chars
            classes = link.get_attribute('class')
            
            if href:
                print(f"\nLink #{idx}:")
                print(f"  Text: {text}")
                print(f"  Class: {classes}")
                print(f"  URL: {href[:80]}...")  # First 80 chars of URL
        except:
            continue
    
    # Check for specific elements
    print("\n" + "="*70)
    print("LOOKING FOR SPECIFIC ELEMENTS:")
    print("="*70)
    
    selectors_to_try = [
        ("a[href*='google.com/maps']", "Google Maps link"),
        ("a[href*='maps.google']", "Google Maps link (alt)"),
        ("a.kba-rest-get-direction", "Get Directions class"),
        ("a.kba-menu", "Menu class"),
        ("div.reviews", "Reviews div"),
        ("[data-type='menu']", "Menu data attribute"),
        ("[data-type='reviews']", "Reviews data attribute"),
        ("a[href*='yelp']", "Yelp link"),
        ("a[target='_blank']", "Any external links"),
    ]
    
    for selector, description in selectors_to_try:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                print(f"\n✓ Found {len(elements)} element(s): {description}")
                print(f"  Selector: {selector}")
                for i, elem in enumerate(elements[:3], 1):  # Show first 3
                    try:
                        print(f"  Element #{i}:")
                        print(f"    Text: {elem.text[:50]}")
                        if elem.get_attribute('href'):
                            print(f"    Href: {elem.get_attribute('href')[:80]}")
                    except:
                        pass
            else:
                print(f"\n✗ NOT FOUND: {description} ({selector})")
        except Exception as e:
            print(f"\n✗ ERROR checking {description}: {e}")
    
    # Search page source
    print("\n" + "="*70)
    print("SEARCHING PAGE SOURCE:")
    print("="*70)
    
    page_source = driver.page_source
    
    keywords = [
        'google.com/maps',
        'maps.google',
        'Get Direction',
        'kba-rest-get-direction',
        'kba-menu',
        'Menu',
        'yelp.com',
        'data-type="menu"',
        'data-type="reviews"'
    ]
    
    for keyword in keywords:
        count = page_source.count(keyword)
        status = "✓" if count > 0 else "✗"
        print(f"  {status} '{keyword}': {count} occurrences")
    
    # Save page source
    with open('seated_debug/restaurant_page_source.html', 'w', encoding='utf-8') as f:
        f.write(page_source)
    print("\n💾 Full page source saved to: seated_debug/restaurant_page_source.html")
    
    # Check if we're actually on the right page
    print("\n" + "="*70)
    print("PAGE VERIFICATION:")
    print("="*70)
    current_url = driver.current_url
    title = driver.title
    print(f"Current URL: {current_url}")
    print(f"Page Title: {title}")
    
    # Check if redirected
    if current_url != url:
        print(f"\n⚠️  WARNING: Page redirected!")
        print(f"   Expected: {url}")
        print(f"   Got: {current_url}")
    
    print("\n" + "="*70)
    print("\n✅ Diagnostic complete!")
    print("\nFiles saved in seated_debug/:")
    print("  • screenshot_1_initial.png")
    print("  • screenshot_2_after_scroll.png")
    print("  • restaurant_page_source.html")
    print("\n💡 TIP: Look at the screenshots to see what the page actually shows")
    print("\nPress Enter to close browser...")
    input()

def main():
    print("\n" + "="*70)
    print("SEATED RESTAURANT PAGE - ENHANCED DIAGNOSTIC")
    print("="*70 + "\n")
    
    print("This tool will:")
    print("  1. Load the restaurant page")
    print("  2. Take screenshots at different stages")
    print("  3. Analyze all links and elements")
    print("  4. Save HTML source for inspection\n")
    
    # Default to Inti in NYC
    default_url = "https://seatedapp.io/restaurant/inti-4521?city=2&offering=dine_in&external_business_id=inti-4521"
    
    print("Enter a restaurant detail page URL")
    print(f"(Press Enter for default: Inti NYC)\n")
    
    url = input("URL: ").strip()
    if not url:
        url = default_url
        print(f"\nUsing: {url}")
    
    driver = setup_driver()
    
    try:
        diagnose_restaurant_page(driver, url)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        
        # Save error screenshot
        try:
            driver.save_screenshot('seated_debug/screenshot_error.png')
            print("\n📸 Error screenshot saved")
        except:
            pass
    finally:
        driver.quit()
        print("\n🏁 Browser closed!")

if __name__ == "__main__":
    main()