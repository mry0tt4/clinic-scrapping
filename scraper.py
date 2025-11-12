import requests
from bs4 import BeautifulSoup
import csv
from urllib.parse import urljoin

def scrape_clinic_details(clinic_url):
    """Scrapes details from a single clinic page."""
    try:
        response = requests.get(clinic_url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        name_element = soup.find('h1')
        name = name_element.text.strip() if name_element else 'N/A'

        if name in ["Our Clinics", "Page not found"]:
            return None

        # Address
        address = 'N/A'
        address_element = soup.select_one('a[href*="maps.google.com"]')
        if address_element:
            address = ' '.join(address_element.get_text(separator=' ', strip=True).split()).lstrip('i ')

        # Email
        email = 'N/A'
        email_element = soup.select_one('a[href^="mailto:"]')
        if email_element:
            email = email_element.get_text(strip=True).lstrip('v ')

        # Phone
        phone = 'N/A'
        phone_elements = soup.select('a[href^="tel:"]')
        if phone_elements:
            for phone_element in phone_elements:
                phone_number = phone_element['href'].replace('tel:', '')
                if '1800366837' not in phone_number:
                    phone = phone_number
                    break
            if phone == 'N/A' and phone_elements:
                phone = phone_elements[0]['href'].replace('tel:', '')


        # Services
        services = 'N/A'
        services_heading = soup.find('h2', string='Services Available')
        if services_heading:
            services_list = services_heading.find_next('div').select('a')
            if services_list:
                services = ', '.join(sorted(list(set([s.text.strip() for s in services_list]))))
        else:
            services_list = soup.select('.services-available .service-item h4 a')
            if not services_list:
                 services_list = soup.select('.entry-content ul li a[href*="/our-services/"]')

            if services_list:
                services = ', '.join(sorted(list(set([s.text.strip() for s in services_list]))))

        return {
            'Name of Clinic': name,
            'Address': address,
            'Email': email,
            'Phone': phone,
            'Services': services
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching {clinic_url}: {e}")
        return None

def scrape_website(base_url):
    """Scrapes all clinic details from the website."""
    try:
        response = requests.get(base_url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        all_clinics_details = []

        # Directly find all clinic links from the main page
        clinic_links = set(urljoin(base_url, a['href']) for a in soup.select('a[href*="/our-clinics/"]'))

        for clinic_url in clinic_links:
            # Filter out non-clinic pages
            if clinic_url != base_url and '/regions/' not in clinic_url and '#clinic-map' not in clinic_url and 'javascript' not in clinic_url:
                clinic_details = scrape_clinic_details(clinic_url)
                if clinic_details:
                    all_clinics_details.append(clinic_details)

        return all_clinics_details

    except requests.exceptions.RequestException as e:
        print(f"Error fetching base URL {base_url}: {e}")
        return []

if __name__ == "__main__":
    base_url = "https://www.myfootdr.com.au/our-clinics/"
    clinics_data = scrape_website(base_url)

    if clinics_data:
        with open('clinics.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Name of Clinic', 'Address', 'Email', 'Phone', 'Services']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(clinics_data)

        print(f"Scraped {len(clinics_data)} clinics and saved to clinics.csv")
    else:
        print("No clinic data scraped.")
