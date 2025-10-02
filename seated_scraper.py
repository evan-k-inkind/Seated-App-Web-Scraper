"""
Seated Restaurant Partner Scraper - Modal-Based Approach
Clicks restaurant cards to open modals and extract links
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import csv
import json
import time
import os
from datetime import datetime
from collections import defaultdict
import re

# City codes from Seated's URL structure
CITIES = {
    'NYC': 2,
    'LA': 1,
    'Chicago': 3,
    'Miami': 4
}

# Create directories
DEBUG_DIR = 'seated_debug'
OUTPUT_DIR = 'seated_output'

def ensure_directories():
    """Create output and debug directories"""
    os.makedirs(DEBUG_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"✓ Created directories: {DEBUG_DIR}/ and {OUTPUT_DIR}/")

def setup_driver(headless=True):
    """Set up Selenium WebDriver"""
    chrome_options = Options()
    if headless:
        chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def scroll_to_load_all(driver, pause_time=2, max_scrolls=20):
    """Scroll page to load all dynamic content"""
    last_height = driver.execute_script("return document.body.scrollHeight")
    scrolls = 0
    
    while scrolls < max_scrolls:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause_time)
        
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
            
        last_height = new_height
        scrolls += 1

def clean_text(text):
    """Clean and normalize text data"""
    if not text:
        return ''
    return re.sub(r'\s+', ' ', text.strip())

def parse_yelp_rating(card_elem):
    """Count lit Yelp stars to get rating"""
    try:
        lit_stars = card_elem.find_elements(By.CSS_SELECTOR, "img[src*='yelp-star-lit']")
        return f"{len(lit_stars)}.0" if lit_stars else ''
    except:
        return ''

def extract_restaurant_data_from_card(card_elem, city_name, idx):
    """Extract basic data from a restaurant card on listing page"""
    restaurant_data = {
        'restaurant_id': f"{city_name}_{idx}",
        'restaurant_name': '',
        'city': city_name,
        'cuisine_type': '',
        'price_range': '',
        'average_seated_rating': '',
        'website': '',
        'google_maps_link': '',
        'rewards_amount': '',
        'description': ''
    }
    
    try:
        # Extract restaurant ID
        rest_id = card_elem.get_attribute('data-id')
        if rest_id:
            restaurant_data['restaurant_id'] = f"{city_name}_{rest_id}"
        
        # Extract restaurant name
        try:
            name_elem = card_elem.find_element(By.CSS_SELECTOR, "h5.restaurant-card-title")
            restaurant_data['restaurant_name'] = clean_text(name_elem.text)
        except:
            restaurant_data['restaurant_name'] = card_elem.get_attribute('data-restaurant-name') or ''
        
        # Extract rewards percentage
        try:
            reward_elem = card_elem.find_element(By.CSS_SELECTOR, ".reward-circle .body-2-line-height-fixed")
            restaurant_data['rewards_amount'] = clean_text(reward_elem.text)
        except:
            pass
        
        # Extract rating from Yelp stars
        restaurant_data['average_seated_rating'] = parse_yelp_rating(card_elem)
        
        # Extract tags (cuisine, price, etc.)
        try:
            tags_elem = card_elem.find_element(By.CSS_SELECTOR, "p.restaurant-tag")
            tags_text = clean_text(tags_elem.text)
            
            # Extract price range
            price_match = re.search(r'\$+', tags_text)
            if price_match:
                restaurant_data['price_range'] = price_match.group(0)
            
            # Extract cuisine
            if '|' in tags_text:
                parts = tags_text.split('|')
                if len(parts) > 1:
                    cuisine_part = parts[1].strip()
                    first_cuisine = cuisine_part.split(',')[0].strip()
                    restaurant_data['cuisine_type'] = first_cuisine
            
            restaurant_data['description'] = tags_text
            
        except:
            pass
        
        return restaurant_data
        
    except Exception as e:
        return None

def click_card_and_extract_links(driver, card_elem, restaurant_data, idx, total, list_url):
    """Click restaurant card to open modal and extract links"""
    try:
        rest_name = restaurant_data['restaurant_name']
        print(f"  [{idx}/{total}] 🍽️  {rest_name[:35]}", end="", flush=True)
        
        # Scroll card into view
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card_elem)
        time.sleep(0.3)
        
        # Click the card using JavaScript
        driver.execute_script("arguments[0].click();", card_elem)
        time.sleep(2)  # Wait for modal to open and content to load
        
        # Now the modal should be open - look for Google Maps link
        try:
            # Try multiple selectors for Google Maps
            maps_selectors = [
                "a.kba-rest-get-direction",
                "a[href*='google.com/maps']",
                "a[href*='maps.google']"
            ]
            
            for selector in maps_selectors:
                try:
                    maps_elem = driver.find_element(By.CSS_SELECTOR, selector)
                    maps_url = maps_elem.get_attribute('href')
                    if maps_url:
                        restaurant_data['google_maps_link'] = maps_url
                        print(f" | 📍", end="", flush=True)
                        break
                except:
                    continue
        except:
            pass
        
        # Look for Menu/Website link
        try:
            menu_selectors = [
                "a.kba-menu",
                "a[href*='menu']",
                "div[data-type='menu'] a"
            ]
            
            for selector in menu_selectors:
                try:
                    menu_elem = driver.find_element(By.CSS_SELECTOR, selector)
                    website_url = menu_elem.get_attribute('href')
                    if website_url and 'seatedapp.io' not in website_url:
                        restaurant_data['website'] = website_url
                        print(f" | 🌐", end="", flush=True)
                        break
                except:
                    continue
        except:
            pass
        
        print()  # New line
        
        # Go back to the listing page
        driver.get(list_url)
        time.sleep(2)
        
        return True
        
    except Exception as e:
        print(f" | ❌ {str(e)}")
        # Try to get back to listing
        try:
            driver.get(list_url)
            time.sleep(2)
        except:
            pass
        return False

def scrape_seated_restaurants(driver, city_name, city_code):
    """Scrape restaurant data for a given city"""
    url = f"https://seatedapp.io/search?city={city_code}&offering=dine_in"
    
    print(f"\n{'='*70}")
    print(f"SCRAPING {city_name.upper()}")
    print('='*70)
    print(f"🌐 URL: {url}")
    
    try:
        driver.get(url)
        time.sleep(4)
        
        # Scroll to load all content
        print(f"  📜 Loading all restaurants...")
        scroll_to_load_all(driver)
        
        # Find restaurant cards
        print(f"  🔍 Finding restaurant cards...")
        restaurant_cards = driver.find_elements(By.CSS_SELECTOR, "div.restaurant-card-map")
        
        if not restaurant_cards:
            print(f"  ❌ No restaurant cards found")
            return []
        
        print(f"  ✅ Found {len(restaurant_cards)} restaurants")
        print(f"  ⚙️  Extracting basic data from cards...\n")
        
        # PHASE 1: Extract basic data from all cards
        restaurants = []
        
        for idx, card in enumerate(restaurant_cards, 1):
            try:
                restaurant_data = extract_restaurant_data_from_card(card, city_name, idx)
                
                if restaurant_data and restaurant_data['restaurant_name']:
                    restaurants.append(restaurant_data)
                    print(f"  [{idx}/{len(restaurant_cards)}] ✓ {restaurant_data['restaurant_name'][:40]}")
                    
            except Exception as e:
                print(f"  [{idx}/{len(restaurant_cards)}] ❌ Error: {str(e)}")
                continue
        
        if not restaurants:
            print(f"\n  ❌ No valid restaurants extracted")
            return []
        
        # PHASE 2: Click each card to open modal and extract links
        print(f"\n  🔗 Clicking cards to extract Google Maps & Website links...")
        print(f"     (Opening modal for each restaurant)\n")
        
        for idx in range(len(restaurants)):
            try:
                # Reload the listing page to get fresh elements
                driver.get(url)
                time.sleep(2)
                
                # Scroll to load all cards again
                scroll_to_load_all(driver, pause_time=1, max_scrolls=15)
                
                # Get fresh list of cards
                fresh_cards = driver.find_elements(By.CSS_SELECTOR, "div.restaurant-card-map")
                
                if idx < len(fresh_cards):
                    click_card_and_extract_links(
                        driver, 
                        fresh_cards[idx], 
                        restaurants[idx], 
                        idx + 1, 
                        len(restaurants),
                        url
                    )
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  [{idx + 1}/{len(restaurants)}] ❌ Error: {str(e)}")
                continue
        
        print(f"\n  ✅ Successfully scraped {len(restaurants)} restaurants from {city_name}")
        return restaurants
        
    except Exception as e:
        print(f"\n  ❌ Error scraping {city_name}: {str(e)}")
        return []

def save_to_csv(all_restaurants, filename='seated_restaurants_master_list.csv'):
    """Save data to CSV"""
    if not all_restaurants:
        print("\n⚠ No restaurants to save")
        return
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    
    fieldnames = [
        'restaurant_id',
        'restaurant_name',
        'city',
        'cuisine_type',
        'price_range',
        'average_seated_rating',
        'website',
        'google_maps_link',
        'rewards_amount',
        'description'
    ]
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(all_restaurants)
    
    print(f"✓ Saved {len(all_restaurants)} restaurants to {filepath}")
    return filepath

def save_to_json(all_restaurants, filename='seated_restaurants_master_list.json'):
    """Save data to JSON"""
    if not all_restaurants:
        return
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    
    by_city = defaultdict(list)
    for restaurant in all_restaurants:
        by_city[restaurant['city']].append(restaurant)
    
    output = {
        'metadata': {
            'scrape_date': datetime.now().strftime('%Y-%m-%d'),
            'scrape_time': datetime.now().strftime('%H:%M:%S'),
            'total_restaurants': len(all_restaurants),
            'cities': list(by_city.keys())
        },
        'restaurants_by_city': dict(by_city),
        'all_restaurants': all_restaurants
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Saved JSON to {filepath}")

def save_city_specific_files(all_restaurants):
    """Save individual CSV files for each city"""
    by_city = defaultdict(list)
    for restaurant in all_restaurants:
        by_city[restaurant['city']].append(restaurant)
    
    for city, restaurants in by_city.items():
        filename = f"seated_restaurants_{city.lower().replace(' ', '_')}.csv"
        save_to_csv(restaurants, filename)

def create_summary_report(all_restaurants, filename='seated_scrape_summary.txt'):
    """Create summary report"""
    if not all_restaurants:
        return
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    
    by_city = defaultdict(list)
    for restaurant in all_restaurants:
        by_city[restaurant['city']].append(restaurant)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("SEATED RESTAURANT SCRAPE SUMMARY\n")
        f.write("="*70 + "\n\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total Restaurants: {len(all_restaurants)}\n\n")
        
        f.write("BREAKDOWN BY CITY:\n")
        f.write("-"*70 + "\n")
        for city in sorted(by_city.keys()):
            restaurants = by_city[city]
            f.write(f"\n{city}: {len(restaurants)} restaurants\n")
            
            with_maps = len([r for r in restaurants if r.get('google_maps_link')])
            with_website = len([r for r in restaurants if r.get('website')])
            with_cuisine = len([r for r in restaurants if r.get('cuisine_type')])
            
            f.write(f"  Google Maps links: {with_maps}/{len(restaurants)} ({with_maps/len(restaurants)*100:.1f}%)\n")
            f.write(f"  Website/Menu links: {with_website}/{len(restaurants)} ({with_website/len(restaurants)*100:.1f}%)\n")
            f.write(f"  Cuisine info: {with_cuisine}/{len(restaurants)} ({with_cuisine/len(restaurants)*100:.1f}%)\n")
        
        f.write("\n" + "="*70 + "\n")
        f.write("OVERALL DATA QUALITY\n")
        f.write("="*70 + "\n")
        total = len(all_restaurants)
        
        metrics = {
            'Google Maps Links': len([r for r in all_restaurants if r.get('google_maps_link')]),
            'Website/Menu Links': len([r for r in all_restaurants if r.get('website')]),
            'Cuisine Type': len([r for r in all_restaurants if r.get('cuisine_type')]),
            'Price Range': len([r for r in all_restaurants if r.get('price_range')]),
            'Average Seated Rating': len([r for r in all_restaurants if r.get('average_seated_rating')]),
            'Rewards Info': len([r for r in all_restaurants if r.get('rewards_amount')])
        }
        
        for metric, count in metrics.items():
            percentage = (count / total * 100) if total > 0 else 0
            f.write(f"\n{metric}: {count}/{total} ({percentage:.1f}%)")
    
    print(f"✓ Saved summary to {filepath}")

def main():
    """Main function"""
    print("\n" + "="*70)
    print("SEATED RESTAURANT SCRAPER - MODAL-BASED APPROACH")
    print("="*70)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    ensure_directories()
    
    print("🔧 CONFIGURATION:")
    print("   Strategy: Click each restaurant card to open modal")
    print("   Extracts: Name, cuisine, price, rating, rewards")
    print("   Links: Google Maps, Restaurant website/menu")
    print("   Estimated time: ~10-15 minutes per city.\n")
    
    headless_choice = input("   Run in headless mode (background)? (y/n, default=y): ").strip().lower()
    headless = headless_choice != 'n'
    
    driver = setup_driver(headless=headless)
    all_restaurants = []
    
    try:
        for city_name, city_code in CITIES.items():
            restaurants = scrape_seated_restaurants(driver, city_name, city_code)
            all_restaurants.extend(restaurants)
            time.sleep(2)
        
        if all_restaurants:
            print(f"\n{'='*70}")
            print("SAVING RESULTS")
            print('='*70 + "\n")
            
            save_to_csv(all_restaurants)
            save_to_json(all_restaurants)
            save_city_specific_files(all_restaurants)
            create_summary_report(all_restaurants)
            
            print(f"\n{'='*70}")
            print("✅ SCRAPING COMPLETE")
            print('='*70)
            print(f"\nTotal: {len(all_restaurants)} restaurants")
            
            by_city = defaultdict(int)
            for r in all_restaurants:
                by_city[r['city']] += 1
            
            print("\nBreakdown:")
            for city in sorted(by_city.keys()):
                print(f"  {city}: {by_city[city]} restaurants")
            
            print(f"\n📁 Files saved in: {OUTPUT_DIR}/")
            print("\nFiles created:")
            print("  • seated_restaurants_master_list.csv (all cities)")
            print("  • seated_restaurants_nyc.csv")
            print("  • seated_restaurants_la.csv")
            print("  • seated_restaurants_chicago.csv")
            print("  • seated_restaurants_miami.csv")
            print("  • seated_restaurants_master_list.json")
            print("  • seated_scrape_summary.txt")
        else:
            print(f"\n❌ NO RESTAURANTS SCRAPED")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        if all_restaurants:
            print("   Saving partial results...")
            save_to_csv(all_restaurants)
            save_to_json(all_restaurants)
            print(f"   Saved {len(all_restaurants)} restaurants")
    except Exception as e:
        print(f"\n❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()
        print(f"\n🏁 End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70 + "\n")

if __name__ == "__main__":
    main()