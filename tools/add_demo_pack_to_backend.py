"""Add /v1/listing-workspace/load-demo-pack endpoint to flutter_host.py."""

from pathlib import Path

HOST_PATH = Path("G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/ipc/flutter_host.py")
text = HOST_PATH.read_text(encoding="utf-8")

demo_pack_method = '''
    @staticmethod
    def load_demo_pack() -> dict[str, Any]:
        """Loads a pre-configured 10-item demo pack into automation workspace."""
        from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage

        demo_products = [
            {
                "title": "2022 Honda Civic Touring Edition",
                "price": "21500",
                "category": "Vehicles",
                "condition": "Used - Like New",
                "location": "Dallas, Texas",
                "description": "Pristine 2022 Honda Civic Touring Edition. Clean Carfax, single owner, all maintenance records available. Heated leather seats, Apple CarPlay, sunroof, and lane assist. Clean Texas title in hand. Serious buyers message for local viewing.",
                "images": [],
                "tags": ["honda", "civic", "touring", "cars"],
            },
            {
                "title": "2021 Toyota RAV4 XLE All-Wheel Drive",
                "price": "24900",
                "category": "Vehicles",
                "condition": "Used - Excellent",
                "location": "Fort Worth, Texas",
                "description": "Super reliable 2021 Toyota RAV4 XLE AWD in magnetic gray. 38,000 miles, cold A/C, power liftgate, safety sense package. Perfect family SUV ready for test drive today.",
                "images": [],
                "tags": ["toyota", "rav4", "suv", "awd"],
            },
            {
                "title": "2020 Ford F-150 SuperCrew XLT 4x4",
                "price": "28750",
                "category": "Vehicles",
                "condition": "Used - Good",
                "location": "Arlington, Texas",
                "description": "Workhorse 2020 Ford F-150 SuperCrew 4x4. 5.0L V8 Coyote engine, tow package, bedliner, new Michelin all-terrain tires. Runs strong with zero mechanical issues. Verified local availability.",
                "images": [],
                "tags": ["ford", "f150", "truck", "4x4"],
            },
            {
                "title": "Luxury 2-Bedroom Modern Apartment (Available Now)",
                "price": "1650",
                "category": "Property Rentals",
                "condition": "New",
                "location": "Plano, Texas",
                "description": "Spacious luxury 2-bed, 2-bath apartment available for immediate move-in. Stainless steel appliances, in-unit washer/dryer, resort-style pool and fitness center. Water and trash included. Inquire for virtual or private in-person tour.",
                "images": [],
                "tags": ["rent", "apartment", "plano", "housing"],
            },
            {
                "title": "Cozy 3-Bed / 2-Bath Single Family Home for Rent",
                "price": "2200",
                "category": "Property Rentals",
                "condition": "New",
                "location": "Frisco, Texas",
                "description": "Beautiful single family home in top-rated school district. Fenced backyard, 2-car garage, updated granite kitchen countertops, pet friendly with deposit. Ready for move-in this month. Message for application link.",
                "images": [],
                "tags": ["home", "house", "rental", "frisco"],
            },
            {
                "title": "Private Master Suite & Bathroom in Quiet Home",
                "price": "850",
                "category": "Room Rental",
                "condition": "New",
                "location": "Denton, Texas",
                "description": "Furnished private master bedroom with attached private bathroom. All utilities included (high-speed gigabit Wi-Fi, electricity, water). Quiet neighborhood close to university and shopping. Clean background required.",
                "images": [],
                "tags": ["room", "master", "denton", "lease"],
            },
            {
                "title": "Herman Miller Aeron Ergonomic Office Chair (Size B)",
                "price": "480",
                "category": "Home & Garden",
                "condition": "Used - Like New",
                "location": "Irving, Texas",
                "description": "Authentic Herman Miller Aeron Chair with posturefit support and fully adjustable arms. Perfect ergonomic mesh with zero tears or sagging. Local pickup in Irving.",
                "images": [],
                "tags": ["herman miller", "chair", "office", "desk"],
            },
            {
                "title": "Sony PlayStation 5 Disc Edition + 2 Wireless Controllers",
                "price": "380",
                "category": "Electronics",
                "condition": "Used - Like New",
                "location": "Garland, Texas",
                "description": "Original Sony PS5 Disc Console in spotless condition. Includes two official DualSense controllers, HDMI 2.1 cable, power cord, and original box. Reset to factory settings, ready to play.",
                "images": [],
                "tags": ["ps5", "playstation", "sony", "gaming"],
            },
            {
                "title": "Solid Oak Farmhouse Dining Table with 6 Chairs",
                "price": "650",
                "category": "Furniture",
                "condition": "Used - Good",
                "location": "Grand Prairie, Texas",
                "description": "Heavy handcrafted solid oak dining set with 6 sturdy matching chairs. Natural rustic finish, very well maintained. Can assist with loading onto truck or trailer.",
                "images": [],
                "tags": ["dining", "table", "oak", "furniture"],
            },
            {
                "title": "Commercial DeWalt 20V MAX 6-Tool Cordless Combo Kit",
                "price": "340",
                "category": "Tools",
                "condition": "New",
                "location": "McKinney, Texas",
                "description": "Brand new in box DeWalt 20V MAX 6-Tool Combo Kit (Drill, Impact Driver, Circular Saw, Reciprocating Saw, Multi-Tool, LED Worklight) with 2 batteries and charger. Unopened manufacturer packaging.",
                "images": [],
                "tags": ["dewalt", "tools", "drill", "construction"],
            },
        ]

        group_data = {
            "mode": "products",
            "products": demo_products,
            "standard": {
                "tabs": 10,
                "tabs_to_open": 10,
                "min_price": "340",
                "max_price": "28750",
                "category": "Mixed",
                "condition": "New",
                "titles": [p["title"] for p in demo_products],
                "description": "Clean, inspected inventory with verified local availability.",
                "locations": [p["location"] for p in demo_products],
                "images": [],
                "title_mode": "Sequential",
                "hide_from_friends": True,
                "door_pickup": True,
                "public_meetup": True,
            },
        }

        group_name = "Demo 50x Thunder Pack"
        AutomationWorkspaceStorage.save_group(group_name, group_data)

        # Assign all available accounts to this group
        try:
            from fbmarketsuite.storage.local_storage import LocalStorage
            acc_data = LocalStorage.load_json("accounts.json") or {}
            acc_list = acc_data.get("accounts", [])
            for a in acc_list:
                acc_id = a.get("id")
                if acc_id:
                    AutomationWorkspaceStorage.assign_account(acc_id, group_name)
        except Exception:
            pass

        return {
            "ok": True,
            "group_name": group_name,
            "product_count": len(demo_products),
            "message": "Demo 50x Thunder Pack loaded successfully! 10 multi-niche items ready to test.",
        }
'''

# Add method to FlutterApiService
if "def load_demo_pack" not in text:
    # Insert right before class FlutterHost or at the end of FlutterApiService
    marker = "    @staticmethod\n    def listing_workspace() -> dict[str, Any]:"
    if marker in text:
        text = text.replace(marker, demo_pack_method + "\n" + marker)
        print("Added load_demo_pack to FlutterApiService!")

# Add route handler
route_snippet = '''            elif route == "/v1/listing-workspace/load-demo-pack":
                payload = FlutterApiService.load_demo_pack()'''

if "/v1/listing-workspace/load-demo-pack" not in text:
    marker_route = 'elif route == "/v1/listing-workspace":'
    if marker_route in text:
        text = text.replace(marker_route, route_snippet + "\n            " + marker_route)
        print("Added /v1/listing-workspace/load-demo-pack route handler!")

HOST_PATH.write_text(text, encoding="utf-8")
print("flutter_host.py updated with load_demo_pack!")
