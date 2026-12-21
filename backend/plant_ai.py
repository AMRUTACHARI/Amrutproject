from __future__ import annotations
import asyncio
import base64
from functools import lru_cache
import io
import logging
import os
from pathlib import Path

import httpx
import numpy as np
from PIL import Image, ImageOps
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logger = logging.getLogger(__name__)

# Complete botanical knowledge for Indian Subcontinental Flora
# All roles, descriptions, issues, remedies, and precautions in English;
# authentic Kannada nicknames stored in 'kannada_name'.
EXPANDED_BOTANICAL_KNOWLEDGE = [
    {
        "stem": "coconut",
        "name": "Coconut Palm (Tengina Mara / Nariyal)",
        "kannada_name": "ತೆಂಗಿನ ಮರ (Tengina Mara)",
        "scientific_name": "Cocos nucifera",
        "family": "Palm Family (Arecaceae)",
        "category": "Palms & Plantation",
        "role": "Revered as 'Kalpavriksha' (the wish-fulfilling tree) across India. It gives sweet coconut water, cooking oil, nutritious coconut meat, coir fibers for ropes and door mats, and strong leaves used for roofing thatch.",
        "description": "A magnificent tall palm growing 20 to 30 meters high with slender ringed trunk and arching feather fronds. Thrives in bright sunshine and well-drained sandy soil.",
        "common_issues": [
            "Leaf Blight",
            "Bud Rot",
            "Rhinoceros Beetle",
            "Potassium Deficiency"
        ],
        "problem_cause": "Damp monsoon humidity allows fungal spores to form brown necrotic leaf spots, while standing rainwater pooling at the central spindle can rot soft young heart leaves.",
        "remedies": [
            "Spray 1% organic Bordeaux mixture or copper oxychloride solution across lower fronds showing leaf spots.",
            "Apply 1 to 2 kg of wood ash or organic potash around the palm basin to strengthen frond cell walls.",
            "Place neem seed cake mixed with coarse river sand inside outer leaf bases to repel boring beetles.",
            "Prune off severely dried, diseased lower fronds and dispose of them far from the grove."
        ],
        "precautions": [
            "Ensure the ground slopes gently away from the trunk base so rainwater never ponds around roots.",
            "Space palms at least 25 feet apart so every frond receives unobstructed natural sunlight.",
            "Feed palms twice a year with compost, vermicompost, and organic micronutrients before monsoon."
        ],
        "aliases": [
            "coconut",
            "coconut palm",
            "tengu",
            "tengina mara",
            "nariyal",
            "thennai",
            "thengu",
            "elaneer",
            "ತೆಂಗಿನ ಮರ",
            "ತೆಂಗು",
            "cocos"
        ]
    },
    {
        "stem": "rose",
        "name": "Rose (Gulabi Gida / Rosa)",
        "kannada_name": "ಗುಲಾಬಿ ಗಿಡ (Gulabi Gida)",
        "scientific_name": "Rosa indica",
        "family": "Rose Family (Rosaceae)",
        "category": "Courtyard & Fragrant Flowers",
        "role": "The queen of garden flowers across India. Used in worship, fragrant garlands, pure rose water (Gulab Jal), and traditional sweet rose petal preserve (Gulkand) known in Ayurveda for cooling body heat.",
        "description": "A beloved perennial woody flowering shrub with prickly stems, dark green serrated leaflets, and fragrant multi-petaled blossoms in vibrant crimson, scarlet, pink, and white.",
        "common_issues": [
            "Black Spot",
            "Powdery Mildew",
            "Aphids",
            "Leaf Curl"
        ],
        "problem_cause": "Excessive humidity or overhead sprinkling leaves moisture on delicate petals and leaves, causing fungal black spot mold and powdery mildew.",
        "remedies": [
            "Spray 5 ml organic cold-pressed neem oil mixed with mild liquid soap in 1 liter water across foliage.",
            "Water early in the morning at the root zone; keep foliage and blooms dry.",
            "Prune dead stems and spent blossoms with clean shears to encourage vigorous new buds.",
            "Dust wood ash or spray baking soda water (5g/L) to prevent fungal mildew."
        ],
        "precautions": [
            "Provide at least 5 to 6 hours of bright morning sunlight daily.",
            "Plant in fertile, porous potting soil mixed with compost and river sand.",
            "Feed every two weeks during spring and winter blooming seasons with organic vermicompost."
        ],
        "aliases": [
            "rose",
            "rose plant",
            "gulabi",
            "gulabi gida",
            "rosa",
            "gulab",
            "gulabi hoovu",
            "ಗುಲಾಬಿ",
            "ಗುಲಾಬಿ ಗಿಡ",
            "ಗುಲಾಬಿ ಹೂವು",
            "red rose"
        ]
    },
    {
        "stem": "bismarck_palm",
        "name": "Bismarck Palm (Silver Fan Palm)",
        "kannada_name": "ಬೆಳ್ಳಿ ಬೀಸಣಿಗೆ ತಾಳೆ (Belli Bisanige Taale)",
        "scientific_name": "Bismarckia nobilis",
        "family": "Palm Family (Arecaceae)",
        "category": "Landscape & Specimen Palm",
        "role": "A grand specimen palm featuring striking silver-blue architectural fan fronds, ideal for tropical landscaping and sunny estates.",
        "description": "A grand solitary palm featuring a stout marble-grey trunk and a symmetrical crown of massive, rigid fan-shaped leaves coated in an intense powdery silver-blue wax.",
        "common_issues": [
            "Leaf Spot",
            "Frond Scorch",
            "Potassium Deficiency"
        ],
        "problem_cause": "Frequent overhead watering leaves wet droplets on the silver fronds, encouraging circular brown fungal spots with yellow halos to develop.",
        "remedies": [
            "Switch to ground drip irrigation and strictly avoid wetting the silver fan leaves with garden sprinklers.",
            "Apply mild copper bio-fungicide if brown circular spots appear on lower silver fronds.",
            "Top-dress soil with slow-release potassium and organic compost to prevent frond edge scorch."
        ],
        "precautions": [
            "Plant in wide open spaces with full glaring sunlight to let the 10-foot-wide silver canopy expand.",
            "Provides exceptional heat and drought tolerance once established in well-drained soil.",
            "Never disturb the sensitive root ball during transplanting."
        ],
        "aliases": [
            "bismarck palm",
            "bismarckia",
            "bismarck",
            "bismarque",
            "bismarck palm tree",
            "bismarckia nobilis",
            "silver fan palm",
            "silver palm",
            "belli taale",
            "belli bisanige taale",
            "ಬೆಳ್ಳಿ ಬೀಸಣಿಗೆ ತಾಳೆ",
            "ಬೆಳ್ಳಿ ತಾಳೆ"
        ]
    },
    {
        "stem": "lipstick_palm",
        "name": "Lipstick Palm (Sealing Wax Palm)",
        "kannada_name": "ಕೆಂಪು ತಾಳೆ / ಲಿಪ್‌ಸ್ಟಿಕ್ ಪಾಮ್ (Kempu Taale / Lipstick Palm)",
        "scientific_name": "Cyrtostachys renda",
        "family": "Palm Family (Arecaceae)",
        "category": "Palms & Plantation",
        "role": "A stunning ornamental clustering palm renowned for its vibrant lacquer-red crownshafts and elegant emerald fronds.",
        "description": "A graceful clustering feather palm with glossy emerald-green fronds and unmistakable, intensely vivid lacquer-red crownshafts and petioles. Demands warm tropical temperatures and generous humidity.",
        "common_issues": [
            "Brown Leaf Tips",
            "Color Loss",
            "Spider Mites"
        ],
        "problem_cause": "Dry air or underwatering causes leaf tips to turn crisp and brown, while lack of moisture fades the vivid crimson red coloration of the stems.",
        "remedies": [
            "Mist fronds daily with soft water and place the container over a wide pebble water humidity tray.",
            "Keep potting soil consistently moist; never let the root zone dry out completely.",
            "Spray mild neem oil or insecticidal soap on frond undersides if spider mites appear."
        ],
        "precautions": [
            "Requires warm temperatures above 18°C; shield from cold AC drafts and dry winter winds.",
            "Provide bright dappled sunlight or gentle morning sun rather than harsh scorching noon heat.",
            "Feed monthly during monsoon and spring with diluted organic seaweed extract."
        ],
        "aliases": [
            "lipstick palm",
            "pink lip stick palm",
            "pink lipstick palm",
            "pink palm",
            "lip stick palm",
            "lipstick",
            "lipstick palm tree",
            "red lipstick palm",
            "sealing wax palm",
            "cyrtostachys renda",
            "cyrtostachys",
            "kempu taale",
            "kempu thaale",
            "kempu mara",
            "ಕೆಂಪು ತಾಳೆ",
            "ಲಿಪ್‌ಸ್ಟಿಕ್ ಪಾಮ್",
            "red palm"
        ]
    },
    {
        "stem": "badam",
        "name": "Badam Plant (Indian Almond / Badami Gida)",
        "kannada_name": "ಬಾದಾಮಿ ಗಿಡ (Badami Gida)",
        "scientific_name": "Terminalia catappa",
        "family": "Leadwood Family (Combretaceae)",
        "category": "Shade & Nut Tree",
        "role": "A magnificent tropical shade tree prized for edible almond-flavored nuts and traditional medicinal leaves.",
        "description": "A magnificent tropical tree with tiers of horizontal branches bearing large, glossy, obovate leathery leaves that turn rich red and copper before shedding. Yields almond-like edible nuts.",
        "common_issues": [
            "Leaf Spot",
            "Caterpillar Defoliation",
            "Chlorosis"
        ],
        "problem_cause": "Damp monsoon conditions cause leaf spot fungus, while leaf-eating caterpillars chew broad foliage during seasonal breaks.",
        "remedies": [
            "Spray 1% copper oxychloride or 5% neem seed extract across foliage showing brown spots.",
            "Remove caterpillar clusters by hand or spray bio-pesticide Bacillus thuringiensis (Bt).",
            "Aerate root soil and top-dress with farmyard manure and wood ash."
        ],
        "precautions": [
            "Plant in open courtyards where its spreading umbrella canopy has ample room to expand.",
            "Requires bright full sunlight and well-draining garden soil.",
            "Tolerates strong coastal breezes and seasonal dry spells."
        ],
        "aliases": [
            "badam",
            "inidan badam",
            "indian badam",
            "badam plant",
            "badam tree",
            "badam mara",
            "badami gida",
            "badami mara",
            "badami",
            "indian almond",
            "sea almond",
            "tropical almond",
            "terminalia catappa",
            "terminalia",
            "ಬಾದಾಮಿ ಗಿಡ",
            "ಬಾದಾಮಿ ಮರ",
            "ಬಾದಾಮಿ"
        ]
    },
    {
        "stem": "tulsi",
        "name": "Tulsi (Holy Basil / Thulasi)",
        "kannada_name": "ತುಳಸಿ (Thulasi)",
        "scientific_name": "Ocimum sanctum",
        "family": "Mint Family (Lamiaceae)",
        "category": "Sacred & Medicinal",
        "role": "The most revered healing plant in Indian homes, worshipped daily in courtyard 'Tulsi Chaura'. Supreme Ayurvedic adaptogen: fresh leaves are chewed or brewed into kadha tea for coughs, respiratory health, and immunity.",
        "description": "A fragrant, bushy branching shrub growing 30 to 75 cm tall with soft hairy green or purple-tinted leaves, square purple stems, and delicate upright spikes of tiny purple flowers.",
        "common_issues": [
            "Leaf Spot",
            "Root Rot",
            "Whiteflies"
        ],
        "problem_cause": "Sprinkling water on leaves during damp evenings causes fungal brown speckles, while letting flower seeds mature drains energy from fresh leaf production.",
        "remedies": [
            "Pinch off dry seed heads (Manjari) regularly to stimulate dense, bushy new leafy growth.",
            "Water directly at the base of the soil in the morning; keep the fragrant foliage dry.",
            "Spray mild sour buttermilk spray (diluted 1:10) or neem seed oil to control fungal spots and small insects."
        ],
        "precautions": [
            "Plant in porous terracotta pots with fast drainage so roots never sit in soggy wet soil.",
            "Place in a sacred, airy spot receiving at least 4 to 6 hours of morning sunlight.",
            "Feed monthly with a handful of organic vermicompost and neem cake powder."
        ],
        "aliases": [
            "tulsi",
            "holy basil",
            "thulasi",
            "tulasi",
            "ತುಳಸಿ",
            "krishna tulsi",
            "rama tulsi",
            "ocimum sanctum"
        ]
    },
    {
        "stem": "neem",
        "name": "Neem Tree (Bevina Mara / Margosa)",
        "kannada_name": "ಬೇವಿನ ಮರ (Bevina Mara)",
        "scientific_name": "Azadirachta indica",
        "family": "Mahogany Family (Meliaceae)",
        "category": "Traditional Medicine",
        "role": "Known as the 'Village Pharmacy' of India. Every part is beneficial: neem leaves purify skin, neem seed oil is the gold standard of organic insect repellent, and fresh neem twigs are used as natural antibacterial toothbrushes (daatun).",
        "description": "A hardy, fast-growing evergreen tree growing 15 to 20 meters tall with a broad rounded canopy of dark-green serrated feather leaves and fragrant white starry blossoms.",
        "common_issues": [
            "Shoot Blight",
            "Leaf Spot",
            "Root Grubs"
        ],
        "problem_cause": "Mirid bugs pierce young shoot flushes and suck sap, leaving brown necrotic drying tips during humid weather breaks.",
        "remedies": [
            "Neem naturally produces its own potent defensive azadirachtin; healthy mature trees heal on their own.",
            "For young saplings, spray mild copper oxychloride if extensive leaf spot lesions occur during heavy monsoon.",
            "Loosen soil around tree base and add compost mixed with Trichoderma."
        ],
        "precautions": [
            "Extremely drought hardy and adaptable to poor dry soils once deep taproot establishes.",
            "Requires full direct sunshine all day long; avoid planting in shaded or swampy areas.",
            "Prune lower branches during dry season to develop a clean, sturdy main trunk."
        ],
        "aliases": [
            "neem",
            "neem tree",
            "bevina mara",
            "bevu",
            "ಬೇವಿನ ಮರ",
            "ಬೇವು",
            "margosa",
            "nimba"
        ]
    },
    {
        "stem": "mango",
        "name": "Mango Tree (Mavina Mara / Aam)",
        "kannada_name": "ಮಾವಿನ ಮರ (Mavina Mara)",
        "scientific_name": "Mangifera indica",
        "family": "Cashew Family (Anacardiaceae)",
        "category": "Fruit Tree",
        "role": "The National Fruit of India and 'King of Fruits' (famous for Alphonso, Kesar, Dasheri, and Banganapalli). Fresh mango leaves are strung across doorways as auspicious festive torans.",
        "description": "A magnificent, long-lived evergreen canopy tree reaching 15 to 30 meters with dense dark-green leathery leaves, copper-red new flush foliage, and fragrant flower panicles yielding golden succulent stone fruits.",
        "common_issues": [
            "Anthracnose Blight",
            "Powdery Mildew",
            "Mango Hopper"
        ],
        "problem_cause": "Cloudy unseasonal rains during flowering spread powdery mold onto blossom panicles, while fungal spores cause dark necrotic spots on wet young leaves.",
        "remedies": [
            "Spray 3g/L copper oxychloride or 5% neem extract to suppress leaf blight and anthracnose lesions.",
            "Dust organic sulfur powder or spray wettable sulfur on flower panicles if whitish powdery mildew appears.",
            "Hang pheromone traps in the orchard canopy to monitor and catch fruit flies naturally."
        ],
        "precautions": [
            "Prune crowded interior dead branches after harvest to let sunlight penetrate the inner canopy.",
            "Collect and compost fallen diseased leaves and rotten fruit to stop spore over-wintering.",
            "Withhold irrigation 2 months prior to flowering to stimulate abundant blossom formation."
        ],
        "aliases": [
            "mango",
            "mango tree",
            "mavina mara",
            "maavu",
            "ಮಾವಿನ ಮರ",
            "ಮಾವು",
            "aam",
            "badami mango",
            "raspuri",
            "alphonso"
        ]
    },
    {
        "stem": "snake_plant",
        "name": "Snake Plant (Haavu Gida / Sansevieria)",
        "kannada_name": "ಹಾವು ಗಿಡ (Haavu Gida)",
        "scientific_name": "Dracaena trifasciata",
        "family": "Asparagaceae",
        "category": "Indoor & Air Purifier",
        "role": "An architectural, virtually indestructible indoor succulent celebrated for active air purification and night oxygen release.",
        "description": "An upright evergreen perennial with stiff, sword-like succulent leaves growing vertically 60 to 120 cm tall. Leaves feature deep green horizontal banding with luminous golden-yellow margins.",
        "common_issues": [
            "Root Rot",
            "Dehydration Wrinkles",
            "Leaf Spot"
        ],
        "problem_cause": "Pouring water into the central leaf rosette or watering too frequently causes underground rhizomes to rot, turning leaves mushy, yellow, and floppy.",
        "remedies": [
            "Immediately stop watering and move plant to a well-ventilated, bright spot.",
            "Remove rotted mushy leaves at the rhizome base using sterilized scissors.",
            "Repot into coarse, free-draining succulent potting mix containing perlite and sand."
        ],
        "precautions": [
            "Water sparingly: once every 2 to 3 weeks in summer, once a month in winter.",
            "Thrives in everything from low indirect light to bright sun; never let water sit in the saucer.",
            "Wipe glossy leaf blades with a soft dry cloth occasionally to remove dust."
        ],
        "aliases": [
            "snake plant",
            "snakeplant",
            "snake",
            "sansevieria",
            "haavu gida",
            "ಹಾವು ಗಿಡ",
            "mother in law s tongue",
            "mother in laws tongue",
            "mother-in-laws-tongue",
            "dracaena trifasciata",
            "dracaena"
        ]
    },
    {
        "stem": "rice",
        "name": "Rice / Paddy (Bhattada Gadde / Nel)",
        "kannada_name": "ಭತ್ತದ ಗದ್ದೆ (Bhattada Gadde)",
        "scientific_name": "Oryza sativa",
        "family": "Grass Family (Poaceae)",
        "category": "Staple Crop",
        "role": "The cornerstone of Indian agriculture and primary staple food for over 800 million citizens. Grown in fertile river valleys and coastal deltas from West Bengal and Punjab to Tamil Nadu. Regarded as sacred and auspicious in Indian ceremonies (Akshata).",
        "description": "An annual wetland grass growing 1 to 1.5 meters tall with slender hollow culms, flat ribbon-like leaves, and arching panicles laden with golden grain spikelets.",
        "common_issues": [
            "Paddy Blast",
            "Bacterial Blight",
            "Stem Borer"
        ],
        "problem_cause": "Excessive chemical nitrogen fertilizer combined with humid overcast weather encourages blast lesions.",
        "remedies": [
            "Spray bio-fungicide (Pseudomonas fluorescens 10g/L) or neem seed kernel extract (NSKE 5%).",
            "Maintain balanced fertilization: incorporate organic vermicompost.",
            "Drain standing paddy water for 24-48 hours to aerate soil."
        ],
        "precautions": [
            "Treat seeds with Trichoderma before nursery sowing.",
            "Maintain optimal floodwater depth (2 to 5 cm) during tillering.",
            "Keep field bunds clean of wild weed grasses."
        ],
        "aliases": [
            "rice",
            "paddy",
            "bhatta",
            "bhattada gadde",
            "ಭತ್ತ",
            "ಭತ್ತದ ಗದ್ದೆ",
            "dhan",
            "nel",
            "oryza"
        ]
    },
    {
        "stem": "aloe_vera",
        "name": "Aloe Vera (Lolesara / Ghritkumari)",
        "kannada_name": "ಲೋಳೆಸರ (Lolesara)",
        "scientific_name": "Aloe barbadensis",
        "family": "Asphodelaceae",
        "category": "Medicinal & Succulent",
        "role": "One of India's favorite healing balcony plants. Thick fleshy leaves contain clear cooling gel used to heal burns, soothe sunburn, hydrate skin, and make Ayurvedic health juice.",
        "description": "A stemless clustering succulent with thick, fleshy grey-green upright leaves armed with soft white serrated teeth.",
        "common_issues": [
            "Root Rot",
            "Leaf Spot",
            "Mealybugs"
        ],
        "problem_cause": "Frequent watering in soggy soil suffocates fleshy roots, causing leaf bases to turn translucent and mushy.",
        "remedies": [
            "Immediately stop watering and allow potting soil to completely dry out.",
            "Prune off mushy outer leaves and dust cut surfaces with natural turmeric powder.",
            "Repot into gritty succulent mix containing sand and red soil."
        ],
        "precautions": [
            "Water only when top 2 inches of soil are dry.",
            "Ensure container has large bottom drainage holes.",
            "Provide 4 to 6 hours of bright indirect sunlight daily."
        ],
        "aliases": [
            "aloe vera",
            "aloe",
            "lolesara",
            "ಲೋಳೆಸರ",
            "ghritkumari",
            "katralai"
        ]
    },
    {
        "stem": "curry_leaf",
        "name": "Curry Leaf (Karibevu / Kadi Patta)",
        "kannada_name": "ಕರಿಬೇವು (Karibevu)",
        "scientific_name": "Murraya koenigii",
        "family": "Citrus Family (Rutaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "Essential aromatic seasoning herb of Indian kitchens. Fresh leaves are sizzled in oil (tadka) for dals, chutneys, and curries. Rich in natural iron and antioxidants, widely used to promote hair growth and good digestion.",
        "description": "A small aromatic evergreen shrub or tree growing 2 to 4 meters tall with pinnate fronds bearing intensely fragrant, glossy dark-green leaflets.",
        "common_issues": [
            "Psyllid Leaf Curl",
            "Black Sooty Mold",
            "Chlorosis"
        ],
        "problem_cause": "Tiny sap-sucking psyllid bugs excrete sticky honeydew on young leaf tips, causing black sooty powder to cover leaves.",
        "remedies": [
            "Spray 5 ml cold-pressed neem oil mixed with 2 ml mild shampoo in 1 liter water under leaves.",
            "Prune back distorted shoot tips to encourage a fresh flush of healthy fragrant foliage.",
            "Apply weekly spray of diluted sour buttermilk or wood ash around soil basin."
        ],
        "precautions": [
            "Thrives in warm, sunny locations with at least 5 to 6 hours of direct sunlight.",
            "Water regularly during hot months, but allow topsoil to dry between waterings.",
            "Feed quarterly with seasoned cow manure or vermicompost."
        ],
        "aliases": [
            "curry leaf",
            "curry leaves",
            "karibevu",
            "ಕರಿಬೇವು",
            "kadi patta",
            "murraya"
        ]
    },
    {
        "stem": "hibiscus",
        "name": "Hibiscus (Dasavala / Gudhal)",
        "kannada_name": "ದಾಸವಾಳ (Dasavala)",
        "scientific_name": "Hibiscus rosa-sinensis",
        "family": "Mallow Family (Malvaceae)",
        "category": "Courtyard & Fragrant Flowers",
        "role": "The sacred flower of Indian homes and temples, offered to Lord Ganesha and Goddess Kali. Fresh hibiscus flowers and leaves are infused in pure coconut oil to make hair oil that strengthens roots and stops hair fall.",
        "description": "A popular tropical evergreen flowering shrub with glossy serrated leaves and large, conspicuous trumpet-shaped blossoms in brilliant crimson, pink, yellow, and orange.",
        "common_issues": [
            "Mealybugs",
            "Bud Drop",
            "Chlorosis"
        ],
        "problem_cause": "Sap-sucking mealybugs colonize soft tender flower buds, while overwatering causes yellowing leaves and bud fall.",
        "remedies": [
            "Spray 5 ml neem oil with mild soap water directly onto mealybug colonies.",
            "Add iron chelate or Epsom salt (magnesium sulfate) to cure yellow leaves.",
            "Pinch off infested bud tips and discard safely."
        ],
        "precautions": [
            "Requires at least 5 to 6 hours of direct sunshine to produce abundant blooms.",
            "Keep soil evenly moist; avoid water stagnation in root zone.",
            "Feed monthly with organic potassium-rich banana peel fertilizer."
        ],
        "aliases": [
            "hibiscus",
            "dasavala",
            "ದಾಸವಾಳ",
            "gudhal",
            "jaswand",
            "shoe flower"
        ]
    },
    {
        "stem": "banana",
        "name": "Banana Plant (Baale Gida / Kela)",
        "kannada_name": "ಬಾಳೆ ಗಿಡ (Baale Gida)",
        "scientific_name": "Musa acuminata",
        "family": "Banana Family (Musaceae)",
        "category": "Fruit Tree & Traditional",
        "role": "Revered as 'Kadali' in sacred ceremonies; provides nutritious bananas, sweet plantain flowers, and biodegradable dining leaf plates.",
        "description": "A gigantic tropical herbaceous perennial with a thick succulent pseudostem and massive paddle-shaped arching green leaves yielding heavy hanging banana bunches.",
        "common_issues": [
            "Panama Wilt",
            "Sigatoka Leaf Spot",
            "Weevil Borer"
        ],
        "problem_cause": "Soil-borne Fusarium fungus clogs water-carrying vascular vessels during warm waterlogged weather.",
        "remedies": [
            "Apply Trichoderma viride enriched bio-compost to root zone.",
            "Spray 1% Bordeaux mixture on leaves displaying brown Sigatoka leaf streaks.",
            "Ensure excellent surface soil drainage to prevent fungal root rot."
        ],
        "precautions": [
            "Plant suckers in deep, rich loamy soil enriched with organic cow manure.",
            "Provide shelter from strong gale winds that tear broad leaf blades.",
            "Irrigate generously during dry weather, mulching soil with dry leaves."
        ],
        "aliases": [
            "banana",
            "banana plant",
            "baale gida",
            "baale mara",
            "ಬಾಳೆ ಗಿಡ",
            "ಬಾಳೆ ಮರ",
            "kela",
            "musa"
        ]
    },
    {
        "stem": "papaya",
        "name": "Papaya (Parangi Hannu / Pappaayi)",
        "kannada_name": "ಪರಂಗಿ ಹಣ್ಣು / ಪಪ್ಪಾಯಿ (Parangi Hannu)",
        "scientific_name": "Carica papaya",
        "family": "Caricaceae",
        "category": "Fruit Tree",
        "role": "A fast-growing tropical fruit loved across India. Rich in digestive enzymes (papain) and vitamins. Fresh papaya leaf juice is widely prepared at home to help raise blood platelets during viral fevers.",
        "description": "A fast-growing semi-woody herbaceous tree with a hollow single trunk, a crown of deeply palmately lobed green leaves, and melon-like succulent orange fruits.",
        "common_issues": [
            "Papaya Ringspot Virus",
            "Stem Rot",
            "Mealybug"
        ],
        "problem_cause": "Aphids transmit mosaic virus between plants, while stagnant water rots the soft sponge-like lower stem base.",
        "remedies": [
            "Drench trunk base with copper oxychloride (3g/L) if waterlogging softens stem tissue.",
            "Spray neem oil or yellow sticky traps to control sap-sucking aphids.",
            "Remove and destroy virus-infected plants with yellow mosaic rings."
        ],
        "precautions": [
            "Never allow water to stand around the trunk base; plant on raised mounds.",
            "Requires full direct tropical sunlight throughout the day.",
            "Apply organic compost and wood ash every two months."
        ],
        "aliases": [
            "papaya",
            "parangi hannu",
            "pappayi",
            "ಪರಂಗಿ ಹಣ್ಣು",
            "ಪಪ್ಪಾಯಿ",
            "carica papaya"
        ]
    },
    {
        "stem": "guava",
        "name": "Guava Tree (Sebe Hannu / Amrood)",
        "kannada_name": "ಸೀಬೆ ಹಣ್ಣು / ಪೇರಲ (Sebe Hannu)",
        "scientific_name": "Psidium guajava",
        "family": "Myrtle Family (Myrtaceae)",
        "category": "Fruit Tree",
        "role": "Known as the 'Apple of the Tropics' in India (famous for Allahabad Safeda and Sardar varieties). Loaded with Vitamin C and dietary fiber. Fresh guava leaves are chewed in home remedies to soothe gums and toothache.",
        "description": "An evergreen small tree or shrub with smooth mottled copper-brown bark, leathery oval leaves with prominent veins, and fragrant white starry blossoms.",
        "common_issues": [
            "Guava Wilt",
            "Fruit Fly",
            "Anthracnose"
        ],
        "problem_cause": "Soil fungus attacks root system in alkaline soils, causing branch wilting from top to bottom.",
        "remedies": [
            "Apply Trichoderma enriched farmyard manure around the root drip line.",
            "Bag developing young fruits in cloth bags to prevent fruit fly egg puncture.",
            "Prune crossing dead interior branches to open canopy to bright sunshine."
        ],
        "precautions": [
            "Extremely adaptable to drought and diverse Indian soil types.",
            "Withhold irrigation for 3-4 weeks prior to monsoon flowering (Bahar treatment).",
            "Spray mild copper fungicide after annual post-harvest pruning."
        ],
        "aliases": [
            "guava",
            "guava tree",
            "sebe hannu",
            "perale",
            "ಸೀಬೆ ಹಣ್ಣು",
            "ಪೇರಲ",
            "amrood",
            "psidium"
        ]
    },
    {
        "stem": "lemon",
        "name": "Lemon / Lime (Nimbekaayi / Nimbu)",
        "kannada_name": "ನಿಂಬೆ ಗಿಡ (Nimbekaayi)",
        "scientific_name": "Citrus limon",
        "family": "Citrus Family (Rutaceae)",
        "category": "Fruit Tree & Kitchen",
        "role": "A staple citrus tree in Indian courtyards, yielding vitamin-rich sour lemons used for daily cooking, refreshing nimbu pani, and traditional remedies.",
        "description": "A small thorny evergreen tree growing 3 to 6 meters tall with glossy ovate green leaves, fragrant white-purple blossoms, and juicy yellow acidic fruits.",
        "common_issues": [
            "Citrus Canker",
            "Leaf Miner",
            "Iron Chlorosis"
        ],
        "problem_cause": "Xanthomonas bacteria enter through leaf scratches during rainy spells, producing raised brown corky blisters.",
        "remedies": [
            "Spray copper oxychloride (3g/L) mixed with neem oil (5ml/L) to suppress canker lesions.",
            "Spray neem extract early in the morning when leaf miner caterpillar trails appear.",
            "Apply ferrous sulfate (iron chelates) and zinc sulfate around tree basin."
        ],
        "precautions": [
            "Plant in full blazing sun with fast-draining gritty loam.",
            "Prune off water shoots and thorny dead twigs annually after fruiting.",
            "Avoid overwatering; allow topsoil to dry before watering again."
        ],
        "aliases": [
            "lemon",
            "lime",
            "nimbekaayi",
            "nimbe",
            "ನಿಂಬೆ ಗಿಡ",
            "ನಿಂಬೆಕಾಯಿ",
            "nimbu",
            "citrus"
        ]
    },
    {
        "stem": "pomegranate",
        "name": "Pomegranate (Dalimbe / Anar)",
        "kannada_name": "ದಾಳಿಂಬೆ ಗಿಡ (Dalimbe)",
        "scientific_name": "Punica granatum",
        "family": "Lythraceae",
        "category": "Fruit Tree",
        "role": "A prized Indian fruit (famous Bhagwa variety) packed with ruby-red juicy seeds (arils). Widely recommended in Ayurvedic nutrition for boosting hemoglobin, strengthening digestion, and improving heart health.",
        "description": "A multi-stemmed deciduous shrub or small tree with glossy narrow oblong leaves, flaming scarlet flowers, and round ruby-red fruits packed with jewel-like edible arils.",
        "common_issues": [
            "Bacterial Blight / Telya",
            "Anar Butterfly",
            "Fruit Cracking"
        ],
        "problem_cause": "Warm humid cloudy weather spreads bacterial blight oily spots on leaves and fruit rinds.",
        "remedies": [
            "Spray copper hydroxide and streptocycline solution on canopy during cloudy monsoon breaks.",
            "Bag young fruits with butter paper or cloth covers to prevent butterfly egg laying.",
            "Maintain consistent drip irrigation to prevent moisture fluctuation fruit splitting."
        ],
        "precautions": [
            "Prune suckers from base to maintain 3-4 strong main stems.",
            "Requires hot, dry climate during fruit ripening for sweet ruby-red arils.",
            "Feed quarterly with organic zinc, boron, and vermicompost."
        ],
        "aliases": [
            "pomegranate",
            "dalimbe",
            "ದಾಳಿಂಬೆ ಗಿಡ",
            "ದಾಳಿಂಬೆ",
            "anar",
            "punica granatum"
        ]
    },
    {
        "stem": "tomato",
        "name": "Tomato (Tamota / Tamatar)",
        "kannada_name": "ಟೊಮೆಟೊ ಗಿಡ (Tamota)",
        "scientific_name": "Solanum lycopersicum",
        "family": "Nightshade Family (Solanaceae)",
        "category": "Vegetable Crop",
        "role": "Essential base vegetable for nearly every Indian curry, dal tadka, chutney, and sambar. Rich in lycopene, vitamin C, and potassium.",
        "description": "A sprawling herbaceous annual growing 1 to 3 meters with glandular pubescent compound leaves, small yellow flowers, and juicy red succulent berry fruits.",
        "common_issues": [
            "Early & Late Blight",
            "Leaf Curl Virus",
            "Blossom End Rot"
        ],
        "problem_cause": "Whiteflies transmit leaf curl virus, while calcium deficiency combined with uneven watering causes black blossom rot.",
        "remedies": [
            "Spray copper oxychloride (2.5g/L) or neem extract for fungal leaf spot blights.",
            "Install yellow sticky traps to trap whiteflies and aphids.",
            "Add agricultural lime, gypsum, or bone meal to supply calcium and balance watering."
        ],
        "precautions": [
            "Stake plants upright with bamboo poles to keep leaves and fruit off wet soil.",
            "Water deeply at base; never wet tomato foliage during late evenings.",
            "Mulch bed with clean straw to prevent soil-splash fungal spore transmission."
        ],
        "aliases": [
            "tomato",
            "tamota",
            "ಟೊಮೆಟೊ",
            "ಟೊಮೆಟೊ ಗಿಡ",
            "tamatar",
            "solanum lycopersicum"
        ]
    },
    {
        "stem": "brinjal",
        "name": "Brinjal / Eggplant (Badanekaayi / Baingan)",
        "kannada_name": "ಬದನೆ ಗಿಡ (Badanekaayi)",
        "scientific_name": "Solanum melongena",
        "family": "Nightshade Family (Solanaceae)",
        "category": "Vegetable Crop",
        "role": "Native to the Indian subcontinent since ancient times. Celebrated in regional delicacies like Baingan Bharta, Baghara Baingan, Gutti Vankaya, and stuffed bharwa baingan.",
        "description": "A bushy perennial herb grown as an annual with coarse lobed leaves, star-shaped violet blossoms, and glossy purple, green, or striped egg-shaped fruits.",
        "common_issues": [
            "Shoot & Fruit Borer",
            "Little Leaf",
            "Bacterial Wilt"
        ],
        "problem_cause": "Leucinodes caterpillar borers drill inside young shoot tips and fruit pulp, while leafhoppers spread mycoplasma little leaf.",
        "remedies": [
            "Clip off drooping withered shoot tips containing borers and destroy them.",
            "Install pheromone traps (Lucinlure) in field to catch borer moths.",
            "Spray neem seed kernel extract (NSKE 5%) weekly to deter leafhoppers."
        ],
        "precautions": [
            "Practice crop rotation; avoid planting after tomato or chilli in the same plot.",
            "Grow resistant varieties like Pusa Purple or local Mattu Gulla.",
            "Provide balanced organic fertilizer with wood ash and vermicompost."
        ],
        "aliases": [
            "brinjal",
            "eggplant",
            "badanekaayi",
            "badane",
            "ಬದನೆ ಗಿಡ",
            "ಬದನೆಕಾಯಿ",
            "baingan",
            "solanum melongena"
        ]
    },
    {
        "stem": "chilli",
        "name": "Green Chilli (Hasi Menasina Kaayi / Mirchi)",
        "kannada_name": "ಹಸಿ ಮೆಣಸಿನಕಾಯಿ ಗಿಡ (Hasi Menasina Kaayi)",
        "scientific_name": "Capsicum annuum",
        "family": "Nightshade Family (Solanaceae)",
        "category": "Vegetable Crop",
        "role": "The fiery soul of Indian gastronomy. Green chillies are slit, chopped, or ground into daily masalas, tadkas, and spicy chutneys across every region of India.",
        "description": "A branching subshrub growing 50 to 120 cm tall with simple ovate leaves, solitary white starry flowers, and pungent green ripening to fiery red pods.",
        "common_issues": [
            "Chilli Leaf Curl & Thrips",
            "Anthracnose Fruit Rot",
            "Damping Off"
        ],
        "problem_cause": "Microscopic thrips and mites suck cell sap from young leaves, causing upward cup-shaped leaf curling.",
        "remedies": [
            "Spray cold-pressed neem oil (5ml/L) with soap water to control thrips and mites.",
            "Spray fermented buttermilk spray (1:10 dilution) weekly to repel sap-suckers.",
            "Dust wood ash mixed with sulfur powder lightly over foliage in early morning."
        ],
        "precautions": [
            "Ensure ridge and furrow planting so roots never sit in stagnant irrigation water.",
            "Intercrop with marigold flowers to trap thrips and nematodes naturally.",
            "Harvest ripe chillies regularly to promote continuous flower setting."
        ],
        "aliases": [
            "chilli",
            "green chilli",
            "menasinakaayi",
            "ಹಸಿ ಮೆಣಸಿನಕಾಯಿ",
            "ಮೆಣಸಿನಕಾಯಿ",
            "mirchi",
            "capsicum"
        ]
    },
    {
        "stem": "ginger",
        "name": "Ginger (Shunti / Adrak)",
        "kannada_name": "ಶುಂಠಿ (Shunti)",
        "scientific_name": "Zingiber officinale",
        "family": "Ginger Family (Zingiberaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "Daily essential in Indian cooking (Adrak / Sonth). Adds zesty warmth to curries, chai, and chutneys. Celebrated in Ayurveda for curing cold, cough, and upset stomach.",
        "description": "An erect herbaceous perennial with slender reed-like pseudostems, lanceolate grass-like green leaves, and aromatic thick knobby underground rhizomes.",
        "common_issues": [
            "Rhizome Soft Rot",
            "Leaf Spot",
            "Shoot Borer"
        ],
        "problem_cause": "Pythium fungus thrives in waterlogged soil during heavy monsoon rains, liquefying underground rhizomes into foul mush.",
        "remedies": [
            "Treat seed rhizomes with Trichoderma viride and Pseudomonas slurry before planting.",
            "Drench raised planting beds with copper oxychloride (3g/L) at first sign of yellowing.",
            "Provide deep drainage trenches between planting beds to carry away excess rain."
        ],
        "precautions": [
            "Plant exclusively on raised beds with 50% coarse sand and well-rotted cattle manure.",
            "Mulch thickly with green tree leaves (Patta mulch) to conserve moisture and add humus.",
            "Rotate crops annually with non-host crops like maize or pulses."
        ],
        "aliases": [
            "ginger",
            "shunti",
            "ಶುಂಠಿ",
            "adrak",
            "zingiber"
        ]
    },
    {
        "stem": "turmeric",
        "name": "Turmeric (Arishina / Haldi)",
        "kannada_name": "ಅರಿಶಿನ (Arishina)",
        "scientific_name": "Curcuma longa",
        "family": "Ginger Family (Zingiberaceae)",
        "category": "Sacred & Spice",
        "role": "The golden spice of India. Powerful natural anti-inflammatory and antiseptic containing curcumin. Essential for every Indian curry, auspicious wedding rituals (haldi ceremony), skincare, and warm golden milk (haldi doodh).",
        "description": "A robust perennial herb with large oblong broad lily-like light green leaves rising from fragrant, brilliant golden-yellow fleshy rhizomes.",
        "common_issues": [
            "Rhizome Rot",
            "Leaf Spot / Colletotrichum",
            "Shoot Borer"
        ],
        "problem_cause": "Stagnant standing water in clay soils rots rhizomes, while humid cloudy weather produces brown eye-shaped leaf lesions.",
        "remedies": [
            "Incorporate bio-control agent Trichoderma harzianum mixed in neem cake into soil.",
            "Spray 1% Bordeaux mixture across broad leaves if brown fungal spots appear.",
            "Dig drainage channels to ensure no rainwater accumulates inside turmeric beds."
        ],
        "precautions": [
            "Mulch beds with dry leaves immediately after planting to protect emerging sprouts.",
            "Harvest when leaves turn dry and golden brown at 8 to 9 months maturity.",
            "Store harvested seed rhizomes in cool, dry sand beds in shade."
        ],
        "aliases": [
            "turmeric",
            "arishina",
            "ಅರಿಶಿನ",
            "haldi",
            "curcuma longa"
        ]
    },
    {
        "stem": "cardamom",
        "name": "Cardamom (Yelakki / Elaichi)",
        "kannada_name": "ಏಲಕ್ಕಿ (Yelakki)",
        "scientific_name": "Elettaria cardamomum",
        "family": "Ginger Family (Zingiberaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "The 'Queen of Spices'. Famous commercial spice grown in the cool misty rainforests of the Western Ghats (Kerala, Karnataka). Used in Indian sweets, biryanis, masala chai, and traditional mouth fresheners.",
        "description": "A majestic evergreen perennial growing 2 to 4 meters tall with large clumping reed stems, silky leaves, and prostrate horizontal panicles bearing ribbed green fragrant capsules.",
        "common_issues": [
            "Katte / Mosaic Virus",
            "Azhukal / Rot",
            "Thrips Scab"
        ],
        "problem_cause": "Banana aphid vectors spread Katte virus causing mottled leaf stripes, while heavy monsoon mists cause capsule rot.",
        "remedies": [
            "Spray 1% Bordeaux mixture on panicles and foliage before onset of southwest monsoon.",
            "Rogue out and burn mosaic-virus infected clumps to prevent grove-wide spread.",
            "Spray bio-pesticide Beauveria bassiana or neem oil for thrips control."
        ],
        "precautions": [
            "Requires 50% dappled canopy shade in humid evergreen rainforest environments.",
            "Mulch clump bases continuously with fallen jungle leaf litter.",
            "Keep soil constantly moist with mist irrigation; never allow roots to dry completely."
        ],
        "aliases": [
            "cardamom",
            "yelakki",
            "ಏಲಕ್ಕಿ",
            "elaichi",
            "elettaria cardamomum"
        ]
    },
    {
        "stem": "black_pepper",
        "name": "Black Pepper (Kari Menasu / Kali Mirch)",
        "kannada_name": "ಕರಿ ಮೆಣಸು (Kari Menasu)",
        "scientific_name": "Piper nigrum",
        "family": "Pepper Family (Piperaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "The 'King of Spices' and 'Black Gold' native to the Malabar coast of Kerala. The world's most popular table spice; enhances nutrient absorption and adds warm pungent flavor to Indian cooking.",
        "description": "A woody evergreen perennial climbing vine with glossy heart-shaped leathery dark green leaves and trailing spikes of green peppercorn drupes that ripen to scarlet red.",
        "common_issues": [
            "Quick Wilt / Phytophthora",
            "Slow Wilt",
            "Pollu Beetle"
        ],
        "problem_cause": "Phytophthora fungus strikes during intense monsoon rain, causing sudden leaf shedding and black vine rot within days.",
        "remedies": [
            "Drench vine base with 1% Bordeaux mixture or copper oxychloride (3g/L) pre-monsoon.",
            "Apply Trichoderma viride enriched neem cake (2 kg per vine) in May-June.",
            "Spray neem seed extract (NSKE 5%) against Pollu beetle berry borers."
        ],
        "precautions": [
            "Train vines on living support trees like silver oak or areca palms with clean base shade.",
            "Ensure zero water stagnation around support tree trunk base.",
            "Prune side runners to keep vine dense, productive, and well aerated."
        ],
        "aliases": [
            "black pepper",
            "kari menasu",
            "ಕರಿ ಮೆಣಸು",
            "kali mirch",
            "piper nigrum"
        ]
    },
    {
        "stem": "areca",
        "name": "Areca Palm / Betel Nut (Adike Mara / Supari)",
        "kannada_name": "ಅಡಿಕೆ ಮರ (Adike Mara)",
        "scientific_name": "Areca catechu",
        "family": "Palm Family (Arecaceae)",
        "category": "Palms & Plantation",
        "role": "A valuable plantation tree in Karnataka, Kerala, and Assam. Produces betel nuts (supari) used in Indian hospitality and ceremonies. Its fallen leaf sheaths are pressed into biodegradable, eco-friendly plates and bowls.",
        "description": "An elegant, tall solitary palm growing 15 to 20 meters high with a smooth slender green trunk and a compact crown of arching pinnate dark-green fronds yielding heavy bunches of orange-red betel nuts.",
        "common_issues": [
            "Kole Roga / Fruit Rot",
            "Yellow Leaf Disease",
            "Inflorescence Dieback"
        ],
        "problem_cause": "Phytophthora fungal spores washed down by heavy continuous monsoon rain cause developing nuts to rot and drop prematurely.",
        "remedies": [
            "Spray 1% Bordeaux mixture thoroughly over nut bunches just before monsoon onset.",
            "Tie polythene rain covers (Kotte) over developing areca nut bunches in heavy rainfall zones.",
            "Apply compost mixed with organic zinc and boron to counter yellow leaf stress."
        ],
        "precautions": [
            "Maintain deep inter-drainage channels to remove standing water during monsoon.",
            "Plant border trees to shield slender palm trunks from scorching south-west sun (Sunscald).",
            "Intercrop with pepper vines and cocoa to optimize shade and soil biology."
        ],
        "aliases": [
            "areca",
            "areca palm",
            "adike mara",
            "adike",
            "ಅಡಿಕೆ ಮರ",
            "ಅಡಿಕೆ",
            "supari",
            "betel nut"
        ]
    },
    {
        "stem": "betel_leaf",
        "name": "Betel Leaf (Veelyada Yele / Paan)",
        "kannada_name": "ವೀಳ್ಯದೆಲೆ (Veelyada Yele)",
        "scientific_name": "Piper betle",
        "family": "Pepper Family (Piperaceae)",
        "category": "Sacred & Spice",
        "role": "Sacred evergreen vine cherished across India for centuries. Traditional Paan is offered as a mark of hospitality, chewed after meals for digestion, and used in every Hindu religious puja and wedding ceremony.",
        "description": "An aromatic perennial evergreen climbing vine with deep green, glossy heart-shaped leaves possessing a warm, spicy, clove-like aromatic scent.",
        "common_issues": [
            "Leaf Rot / Blight",
            "Foot Rot",
            "Red Mites"
        ],
        "problem_cause": "Excessive soil moisture and dense humid shade foster fungal mycelium that spreads dark watery rot patches across heart leaves.",
        "remedies": [
            "Spray mild 0.5% Bordeaux mixture across leaf undersides during monsoon breaks.",
            "Regulate shade; thin living support trees to let gentle morning sunlight reach vines.",
            "Drench vine root mounds with bio-fungicide Trichoderma in cow dung slurry."
        ],
        "precautions": [
            "Grow in specialized shade conservatories (Paan Bareja) or along shaded fence trellises.",
            "Water with fine mist sprinkler; never flood vine root collars with stagnant water.",
            "Feed monthly with fermented mustard oil cake slurry or vermicompost."
        ],
        "aliases": [
            "betel leaf",
            "veelyada yele",
            "ವೀಳ್ಯದೆಲೆ",
            "paan",
            "piper betle"
        ]
    },
    {
        "stem": "jasmine",
        "name": "Jasmine (Mallige / Mogra)",
        "kannada_name": "ಮಲ್ಲಿಗೆ (Mallige)",
        "scientific_name": "Jasminum sambac",
        "family": "Olive Family (Oleaceae)",
        "category": "Courtyard & Fragrant Flowers",
        "role": "One of India's most cherished fragrant flowers. Woven into traditional festive hair garlands (gajras), offered in daily temple prayers, and used in perfumes and cooling herbal teas.",
        "description": "A small climbing or scrambling evergreen shrub with glossy oval leaves and intensely fragrant starry pure-white blossoms opening at dusk.",
        "common_issues": [
            "Bud Worm",
            "Leaf Blight",
            "Red Spider Mites"
        ],
        "problem_cause": "Tiny caterpillars bore into fresh flower buds before they open, turning white petals into dried brown hollow husks.",
        "remedies": [
            "Spray neem seed extract (NSKE 5%) or Bacillus thuringiensis (Bt) at flower bud initiation.",
            "Spray wettable sulfur (2g/L) or neem oil to eliminate red spider mites under leaves.",
            "Prune bushes heavily in January-February to stimulate vigorous flowering flush."
        ],
        "precautions": [
            "Requires at least 5 to 6 hours of hot open sunlight daily for fragrant floral oil synthesis.",
            "Withhold watering for 15 days before seasonal pruning to induce dormancy, then fertilize heavily.",
            "Apply seasoned farmyard manure and vermicompost around root drip zone."
        ],
        "aliases": [
            "jasmine",
            "mallige",
            "ಮಲ್ಲಿಗೆ",
            "mysore mallige",
            "mogra",
            "jasminum sambac"
        ]
    },
    {
        "stem": "marigold",
        "name": "Marigold (Chendu Hoovu / Genda)",
        "kannada_name": "ಚೆಂಡು ಹೂವು (Chendu Hoovu)",
        "scientific_name": "Tagetes erecta",
        "family": "Daisy Family (Asteraceae)",
        "category": "Courtyard & Fragrant Flowers",
        "role": "The festival flower of India, seen in every celebration from Diwali to weddings. Farmers plant marigolds around vegetables because its roots naturally keep harmful soil worms (nematodes) away.",
        "description": "A vigorous upright bushy annual with finely divided aromatic feathery leaves and large, dense pompom-like flower heads in brilliant golden-yellow and bright orange.",
        "common_issues": [
            "Leaf Spot / Blight",
            "Powdery Mildew",
            "Collar Rot"
        ],
        "problem_cause": "High humidity combined with crowded planting spreads Alternaria leaf spots, while overwatering causes damping off.",
        "remedies": [
            "Space plants at least 1.5 feet apart to allow full air circulation around bushy stems.",
            "Spray mild baking soda solution (5g/L) or copper oxychloride for leaf blights.",
            "Water directly into soil; keep orange flower heads completely dry."
        ],
        "precautions": [
            "Plant as companion intercrop around vegetables to repel soil nematodes naturally.",
            "Pinch off central growing tips when saplings are 6 inches tall to encourage dense bushy branches.",
            "Deadhead faded blooms regularly to prolong flower harvest for months."
        ],
        "aliases": [
            "marigold",
            "chendu hoovu",
            "ಚೆಂಡು ಹೂವು",
            "genda",
            "tagetes"
        ]
    },
    {
        "stem": "lotus",
        "name": "Indian Lotus (Kamala / Kamal)",
        "kannada_name": "ಕಮಲ (Kamala)",
        "scientific_name": "Nelumbo nucifera",
        "family": "Nelumbonaceae",
        "category": "Courtyard & Fragrant Flowers",
        "role": "The National Flower of India. Sacred symbol of purity, beauty, and wisdom associated with Goddess Lakshmi and Goddess Saraswati. Every part is eaten or used: lotus seeds (makhana), lotus root (kamal kakdi), and broad leaves.",
        "description": "A majestic aquatic perennial with large round peltate water-repellent leaves rising above water surface and magnificent multi-petaled fragrant pink and white blossoms.",
        "common_issues": [
            "Algae Choking",
            "Caterpillar",
            "Tuber Rot"
        ],
        "problem_cause": "Stagnant, foul pond water without aeration or sunlight creates anaerobic conditions that rot rhizome tubers.",
        "remedies": [
            "Keep water clean, aerated, and replenish with fresh water weekly.",
            "Add beneficial pond snails or guppy fish to keep algae and mosquito larvae in check.",
            "Dust wood ash over floating leaves to control leaf-chewing caterpillars naturally."
        ],
        "precautions": [
            "Requires at least 6 hours of direct scorching sunlight daily to produce blooms.",
            "Plant tubers horizontally in rich clay-loam soil topped with sand in large aquatic tubs.",
            "Feed monthly during summer growth with compressed fertilizer pellets inserted deep into soil."
        ],
        "aliases": [
            "lotus",
            "kamala",
            "ಕಮಲ",
            "kamal",
            "nelumbo nucifera"
        ]
    },
    {
        "stem": "jackfruit",
        "name": "Jackfruit (Halasina Mara / Kathal)",
        "kannada_name": "ಹಲಸಿನ ಮರ (Halasina Mara)",
        "scientific_name": "Artocarpus heterophyllus",
        "family": "Mulberry Family (Moraceae)",
        "category": "Fruit Tree",
        "role": "The largest tree fruit in the world, state fruit of Kerala and Tamil Nadu. Raw green jackfruit is loved as a hearty vegetable meat substitute, while golden ripe pods (kathal/chakka) are sweet and aromatic.",
        "description": "A massive, dense evergreen canopy tree growing 15 to 25 meters tall with leathery glossy dark green leaves, cauliflorous flowering on the main trunk, and giant spiky fruits.",
        "common_issues": [
            "Rhizopus Fruit Rot",
            "Stem Borer",
            "Mealybug"
        ],
        "problem_cause": "Warm humid rainfall causes fungal spores to infect tender young female flowers, turning them into black fuzzy moldy rots.",
        "remedies": [
            "Spray copper oxychloride (3g/L) across female flower heads on trunk before monsoon rain.",
            "Bag developing young fruits in mesh nylon sacks or porous paper bags.",
            "Clear tree trunk of creepers and dead bark to deny shelter to boring beetles."
        ],
        "precautions": [
            "Thrives in deep, free-draining sandy loam; cannot tolerate stagnant waterlogged subsoil.",
            "Requires wide open garden space for its magnificent spreading canopy.",
            "Harvest mature fruits when rind spines flatten and emit sweet tropical aroma."
        ],
        "aliases": [
            "jackfruit",
            "halasina mara",
            "halasu",
            "ಹಲಸಿನ ಮರ",
            "ಹಲಸು",
            "kathal",
            "artocarpus"
        ]
    },
    {
        "stem": "amla",
        "name": "Amla / Indian Gooseberry (Nellikayi)",
        "kannada_name": "ನೆಲ್ಲಿಕಾಯಿ (Nellikayi)",
        "scientific_name": "Phyllanthus emblica",
        "family": "Phyllanthaceae",
        "category": "Traditional Medicine",
        "role": "One of the richest natural sources of Vitamin C on Earth. Principal ingredient in Chyawanprash and Triphala. Revered in India for longevity, digestion, glowing skin, and strong black hair.",
        "description": "A small to medium deciduous tree with light grey peeling bark, feathery light-green pinnate foliage, and smooth translucent greenish-yellow round fruits with six vertical furrows.",
        "common_issues": [
            "Amla Rust",
            "Fruit Rot",
            "Bark Borer"
        ],
        "problem_cause": "Ravenelia rust fungus produces small rusty-brown powdery blisters on leaves and developing green fruits during humid months.",
        "remedies": [
            "Spray wettable sulfur (3g/L) or copper oxychloride at first sign of rust pustules.",
            "Clean borer holes with wire hook and inject neem oil emulsion, then seal with wet clay.",
            "Collect and compost fallen diseased leaves and fruits away from the orchard."
        ],
        "precautions": [
            "Extremely hardy and drought-tolerant once established in alkaline, dry or stony soils.",
            "Prune interior branches to train modified central leader system for heavy fruiting.",
            "Apply balanced compost and bio-fertilizers annually before monsoon."
        ],
        "aliases": [
            "amla",
            "nellikayi",
            "ನೆಲ್ಲಿಕಾಯಿ",
            "indian gooseberry",
            "phyllanthus emblica"
        ]
    },
    {
        "stem": "moringa",
        "name": "Moringa / Drumstick (Nuggekayi / Sahjan)",
        "kannada_name": "ನುಗ್ಗೆಕಾಯಿ (Nuggekayi)",
        "scientific_name": "Moringa oleifera",
        "family": "Moringaceae",
        "category": "Vegetable & Medicinal",
        "role": "India's legendary 'Miracle Tree'. Tender drumstick pods are stars of South Indian Sambar and Avial, while nutrient-dense moringa leaves are packed with iron, calcium, and vitamins.",
        "description": "A fast-growing slender tree with whitish-grey bark, tripinnate feathery light green foliage, fragrant creamy-white blossoms, and long ribbed pendulous green drumstick pods.",
        "common_issues": [
            "Hairy Caterpillar",
            "Bud Midge",
            "Root Rot in Waterlogging"
        ],
        "problem_cause": "Hairy caterpillars swarm trunks at night and strip entire foliage bare, while stagnant clay water rots brittle tuberous roots.",
        "remedies": [
            "Band tree trunk with sticky tape or kerosene ring to prevent caterpillars crawling up.",
            "Spray neem seed kernel extract (NSKE 5%) or Bacillus thuringiensis across leaves.",
            "Improve soil drainage immediately; drumstick roots cannot tolerate sitting in mud."
        ],
        "precautions": [
            "Pinch main trunk tip at 3 feet height to encourage multi-branching bushy umbrella canopy.",
            "Thrives in sandy, well-draining soil with bright scorching sunshine.",
            "Harvest tender green pods before seeds harden inside."
        ],
        "aliases": [
            "moringa",
            "drumstick",
            "nuggekayi",
            "nugge",
            "ನುಗ್ಗೆಕಾಯಿ",
            "ನುಗ್ಗೆ",
            "sahjan",
            "moringa oleifera"
        ]
    },
    {
        "stem": "coffee",
        "name": "Coffee Plant (Kaafi Gida / Kaapi)",
        "kannada_name": "ಕಾಫಿ ಗಿಡ (Kaafi Gida)",
        "scientific_name": "Coffea arabica",
        "family": "Madder Family (Rubiaceae)",
        "category": "Palms & Plantation",
        "role": "Cultivated under natural rainforest shade in Karnataka (Chikmagalur, Coorg), Kerala (Wayanad), and Tamil Nadu. Famous for authentic South Indian filter coffee.",
        "description": "An evergreen understory shrub or small tree with glossy dark green elliptic leaves, sweetly fragrant jasmine-like white blossoms, and clusters of berries ripening from green to ruby-red.",
        "common_issues": [
            "Coffee Leaf Rust",
            "White Stem Borer",
            "Berry Borer"
        ],
        "problem_cause": "Hemileia vastatrix fungal spores germinate on wet leaf undersides during monsoon, forming orange-yellow powdery spots.",
        "remedies": [
            "Spray 0.5% neutral Bordeaux mixture on leaf undersides before monsoon and after heavy rains.",
            "Swab tree main stem with lime wash or neem oil emulsion to prevent stem borer beetles.",
            "Install berry borer traps with ethanol-methanol lures in the plantation."
        ],
        "precautions": [
            "Cultivate under mixed two-tier jungle shade canopy (Silver oak, fig, cedar).",
            "Requires well-drained acidic forest soil rich in organic leaf humus.",
            "Prune dead suckers and crossing lateral branches after harvest."
        ],
        "aliases": [
            "coffee",
            "kaafi gida",
            "kaafi",
            "ಕಾಫಿ ಗಿಡ",
            "ಕಾಫಿ",
            "kaapi",
            "coffea arabica"
        ]
    },
    {
        "stem": "tea",
        "name": "Tea Bush (Chaha Gida / Chai)",
        "kannada_name": "ಚಹಾ ಗಿಡ (Chaha Gida)",
        "scientific_name": "Camellia sinensis",
        "family": "Tea Family (Theaceae)",
        "category": "Palms & Plantation",
        "role": "India's beloved national beverage and commercial plantation pride of Assam, Darjeeling, and the Nilgiri hills. Over 1 billion cups of chai are savored daily across India.",
        "description": "An evergreen branching shrub with glossy, dark green lanceolate serrated leaves maintained at waist-height through regular harvesting of tender 'two leaves and a bud'.",
        "common_issues": [
            "Blister Blight",
            "Red Spider Mite",
            "Tea Mosquito Bug"
        ],
        "problem_cause": "Prolonged mist, heavy fog, and overcast monsoon conditions allow blister blight fungus to infect tender young flush leaves.",
        "remedies": [
            "Spray copper oxychloride (2g/L) combined with systemic bio-fungicide weekly during monsoon.",
            "Spray wettable sulfur or neem oil for red spider mites on older maintenance foliage.",
            "Pluck tea regularly on a 7-day round to remove infected tender leaf flushes."
        ],
        "precautions": [
            "Thrives on acidic, well-draining hill slopes with mist and cool temperatures (15-28°C).",
            "Maintain moderate high shade canopy with Grevillea robusta trees.",
            "Prune bushes periodically to maintain a clean flat plucking table."
        ],
        "aliases": [
            "tea",
            "tea bush",
            "chaha gida",
            "chaha",
            "ಚಹಾ ಗಿಡ",
            "ಚಹಾ",
            "chai",
            "camellia sinensis"
        ]
    },
    {
        "stem": "coriander",
        "name": "Coriander (Kothambari / Dhania)",
        "kannada_name": "ಕೊತ್ತಂಬರಿ (Kothambari)",
        "scientific_name": "Coriandrum sativum",
        "family": "Carrot Family (Apiaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "Indispensable fresh herb garnishing every Indian dish, and whole or ground coriander seeds are a cornerstone of garam masala and curry powders.",
        "description": "A delicate fast-growing annual herb with feathery deeply divided aromatic leaves, umbrella-like clusters of white to pale pink blossoms, and round aromatic seed capsules.",
        "common_issues": [
            "Powdery Mildew",
            "Fusarium Wilt",
            "Stem Gall"
        ],
        "problem_cause": "Cool cloudy nights followed by warm days create white powdery fungal coating that stunts tender leaves.",
        "remedies": [
            "Spray diluted sour buttermilk (1:10) or wettable sulfur (2g/L) at first sign of white mold.",
            "Drench nursery beds with Trichoderma bio-compost before seed sowing.",
            "Harvest fresh tender leaves before plant bolts into premature flower spikes."
        ],
        "precautions": [
            "Split coriander seed capsules gently into halves before sowing to speed germination.",
            "Provide partial shade during hot summer months to prevent premature bolting.",
            "Keep soil evenly moist with fine rose-can watering."
        ],
        "aliases": [
            "coriander",
            "kothambari",
            "ಕೊತ್ತಂಬರಿ",
            "dhania",
            "coriandrum sativum"
        ]
    },
    {
        "stem": "fenugreek",
        "name": "Fenugreek (Menthya / Methi)",
        "kannada_name": "ಮೆಂತ್ಯ (Menthya)",
        "scientific_name": "Trigonella foenum-graecum",
        "family": "Legume Family (Fabaceae)",
        "category": "Kitchen Spice & Herb",
        "role": "Beloved winter green leafy vegetable in India (Methi Thepla, Aloo Methi, Methi Paratha) and bitter aromatic seeds used in pickles and Ayurvedic digestion remedies.",
        "description": "An annual slender herb growing 30 to 60 cm tall with light green clover-like trifoliate leaves, small yellowish-white pea blossoms, and slender curved pods filled with golden seeds.",
        "common_issues": [
            "Powdery Mildew",
            "Root Rot",
            "Aphids"
        ],
        "problem_cause": "Damp, poorly draining soil and crowded seedling spacing foster powdery mildew and seedling damping off.",
        "remedies": [
            "Spray baking soda spray (5g/L) or neem seed oil across leaves.",
            "Thin out crowded seedlings to allow full morning sun to reach soil.",
            "Avoid overwatering; keep surface soil lightly moist but well aerated."
        ],
        "precautions": [
            "Harvest tender microgreen leaves within 20 to 25 days of sowing.",
            "Enriches soil naturally through nitrogen-fixing root nodules.",
            "Grows easily in shallow terrace containers and windowsill trays."
        ],
        "aliases": [
            "fenugreek",
            "menthya",
            "ಮೆಂತ್ಯ",
            "methi",
            "trigonella"
        ]
    },
    {
        "stem": "mustard",
        "name": "Mustard (Sasive / Sarson)",
        "kannada_name": "ಸಾಸಿವೆ (Sasive)",
        "scientific_name": "Brassica nigra",
        "family": "Mustard Family (Brassicaceae)",
        "category": "Staple & Oilseed",
        "role": "An ancient culinary and agricultural crop providing pungent tempering mustard seeds, nutritious green saag, and therapeutic cold-pressed mustard oil.",
        "description": "A vigorous upright annual growing 1 to 2 meters tall with lobed green leaves and sea of brilliant golden-yellow flowers yielding slender pods packed with pungent black seeds.",
        "common_issues": [
            "White Rust",
            "Mustard Aphids",
            "Alternaria Blight"
        ],
        "problem_cause": "Prolonged cold, cloudy, and humid weather encourages massive colonies of green aphids that suck plant sap.",
        "remedies": [
            "Spray neem seed kernel extract (NSKE 5%) or soap emulsion at first sighting of aphids.",
            "Spray copper oxychloride (2.5g/L) if white chalky pustules appear on leaf undersides.",
            "Conserve natural predators like ladybird beetles which eat hundreds of aphids daily."
        ],
        "precautions": [
            "Sow seeds in well-prepared fertile loam with good subsoil drainage.",
            "Requires bright full sunlight and cool weather during vegetative growth.",
            "Harvest golden dry pods before they shatter in the afternoon sun."
        ],
        "aliases": [
            "mustard",
            "sasive",
            "ಸಾಸಿವೆ",
            "sarson",
            "rai",
            "brassica"
        ]
    },
    {
        "stem": "wheat",
        "name": "Wheat (Godhi / Gehun)",
        "kannada_name": "ಗೋಧಿ (Godhi)",
        "scientific_name": "Triticum aestivum",
        "family": "Grass Family (Poaceae)",
        "category": "Staple Crop",
        "role": "India's foremost rabi (winter) food crop, sustaining millions of families with daily rotis, chapatis, and parathas across Punjab, Haryana, Uttar Pradesh, and Madhya Pradesh.",
        "description": "An annual cereal grass growing 60 to 120 cm tall with narrow linear flat green leaves, sturdy hollow tillers, and dense terminal spikes laden with nutritious golden grains.",
        "common_issues": [
            "Stripe / Brown Rust",
            "Karnal Bunt",
            "Termites"
        ],
        "problem_cause": "Airborne Puccinia fungal spores blown across plains germinate on dew-covered leaves during cool foggy weather.",
        "remedies": [
            "Spray bio-fungicide (Trichoderma viride) or copper solutions at first yellow stripe sign.",
            "Apply neem cake powder into soil to repel subterranean termites naturally.",
            "Treat seeds with bio-agent before sowing to prevent seed-borne bunt diseases."
        ],
        "precautions": [
            "Sow at optimal soil temperature (20-22°C) in fertile, moisture-retentive black loam.",
            "Provide critical irrigations at Crown Root Initiation (CRI) and grain flowering stages.",
            "Grow certified rust-resistant subcontinental varieties."
        ],
        "aliases": [
            "wheat",
            "godhi",
            "ಗೋಧಿ",
            "gehun",
            "triticum"
        ]
    },
    {
        "stem": "sugarcane",
        "name": "Sugarcane (Kabbu / Ganna)",
        "kannada_name": "ಕಬ್ಬು (Kabbu)",
        "scientific_name": "Saccharum officinarum",
        "family": "Grass Family (Poaceae)",
        "category": "Staple Crop",
        "role": "Premier commercial agro-industrial crop in Maharashtra, Uttar Pradesh, and Karnataka. Yields refreshing sweet sugarcane juice (gannne ka ras), pure mineral-rich jaggery (gur), sugar, and nutritious green livestock fodder.",
        "description": "A massive perennial tropical grass growing 3 to 6 meters tall with stout jointed fibrous stalks rich in sweet sucrose sap and long arching ribbon-like leaves with serrate edges.",
        "common_issues": [
            "Red Rot",
            "Early Shoot Borer",
            "Woolly Aphid"
        ],
        "problem_cause": "Colletotrichum fungus invades through seed setts or borer wounds, turning inner stalk pith blood-red with sour alcoholic smell.",
        "remedies": [
            "Treat seed setts in hot water (52°C for 30 mins) or Trichoderma slurry before planting.",
            "Release egg parasitoid wasps (Trichogramma chilonis) to control shoot borer caterpillars.",
            "Spray 5% neem extract to suppress woolly aphid colonies on leaf undersides."
        ],
        "precautions": [
            "Plant healthy disease-free setts from certified nursery mother plots.",
            "Earthing-up ridges twice during active growth to anchor tall canes against lodging.",
            "Avoid excessive chemical nitrogen; balance with organic press-mud compost and potash."
        ],
        "aliases": [
            "sugarcane",
            "kabbu",
            "ಕಬ್ಬು",
            "ganna",
            "saccharum"
        ]
    },
    {
        "stem": "cotton",
        "name": "Cotton (Hatti / Kapas)",
        "kannada_name": "ಹತ್ತಿ (Hatti)",
        "scientific_name": "Gossypium hirsutum",
        "family": "Mallow Family (Malvaceae)",
        "category": "Industrial & Fiber Crop",
        "role": "Known as 'White Gold' across Gujarat, Maharashtra, Telangana, and Punjab. Powers India's world-renowned textile heritage from ancient handloom khadi to modern cotton apparel.",
        "description": "A branching subshrub growing 1 to 2 meters tall with broad lobed green leaves, creamy-yellow blossoms turning pink, and spherical fruit bolls bursting open with fluffy white lint fibers.",
        "common_issues": [
            "Pink Bollworm",
            "Cotton Leaf Curl",
            "Whitefly & Jassid"
        ],
        "problem_cause": "Nocturnal pink bollworm moths lay eggs on flowers; larvae bore directly inside bolls and eat developing cotton lint and seeds.",
        "remedies": [
            "Install pheromone traps (Pectino-lure) at 5 per acre to monitor and trap bollworm moths.",
            "Spray neem seed kernel extract (NSKE 5%) or Bacillus thuringiensis (Bt bio-spray).",
            "Spray copper oxychloride (3g/L) for angular leaf spot and bacterial blight."
        ],
        "precautions": [
            "Avoid extending ratoon crop beyond January to break pink bollworm life cycle.",
            "Plant pigeon pea or castor as border trap crops around the cotton field.",
            "Thrives in deep, moisture-retentive black cotton soil with full direct sunlight."
        ],
        "aliases": [
            "cotton",
            "hatti",
            "ಹತ್ತಿ",
            "kapas",
            "gossypium"
        ]
    },
    {
        "stem": "bamboo",
        "name": "Bamboo (Bidiru / Baans)",
        "kannada_name": "ಬಿದಿರು (Bidiru)",
        "scientific_name": "Bambusa vulgaris",
        "family": "Grass Family (Poaceae)",
        "category": "Forest & Construction",
        "role": "Known as 'Green Gold' of India. Provides sustainable building poles, fencing, paper pulp, baskets, handicrafts, and delicious tender bamboo shoots used in traditional curries. Its roots protect riverbanks from washing away.",
        "description": "A giant woody evergreen perennial grass forming dense clumps of tall hollow culms reaching 10 to 20 meters with drooping leafy branches and feathery green foliage.",
        "common_issues": [
            "Bamboo Borer",
            "Foliar Blight",
            "Bamboo Aphids"
        ],
        "problem_cause": "Humid stagnant thicket air fosters fungal blight on crowded inner culm shoots.",
        "remedies": [
            "Thin out congested dead culms from clump center to allow sunlight and wind passage.",
            "Spray neem seed oil on emerging culms to protect them from boring beetles.",
            "Treat harvested culms by soaking in 5% borax solution to protect from wood-boring powder beetles."
        ],
        "precautions": [
            "Plant in riverside borders or soil-erosion prone slopes where roots bind soil firmly.",
            "Water deeply during initial 2 years of establishment; completely drought-tolerant later.",
            "Never clear-cut entire clump; harvest only 3+ year old mature outer culms."
        ],
        "aliases": [
            "bamboo",
            "bidiru",
            "ಬಿದಿರು",
            "baans",
            "bambusa"
        ]
    },
    {
        "stem": "money_plant",
        "name": "Money Plant (Mani Plant / Pothos)",
        "kannada_name": "ಮನಿ ಪ್ಲಾಂಟ್ (Money Plant)",
        "scientific_name": "Epipremnum aureum",
        "family": "Arum Family (Araceae)",
        "category": "Indoor & Air Purifier",
        "role": "A popular indoor and courtyard vining climber cherished in Indian households for vibrant variegated heart-shaped leaves and indoor air purification.",
        "description": "An evergreen climbing vine with glossy heart-shaped foliage marbled with luminous streaks of yellow and creamy-white, climbing via aerial clinging roots.",
        "common_issues": [
            "Root Rot from Stagnant Water",
            "Leaf Yellowing",
            "Sunburn"
        ],
        "problem_cause": "Keeping roots in stagnant un-aerated water or dark corner causes fungal decay and leaf drop.",
        "remedies": [
            "Change water in vase every 7 days and clean glass container thoroughly.",
            "If grown in soil, allow top 1 inch of soil to dry before watering again.",
            "Move to a bright location with filtered indirect natural light."
        ],
        "precautions": [
            "Strictly avoid harsh direct afternoon sunlight which bleaches and burns foliage.",
            "Wipe leaves with moist cloth weekly to remove indoor settling dust.",
            "Provide moss pole for aerial roots to cling and produce larger leaves."
        ],
        "aliases": [
            "money plant",
            "moneyplant",
            "mani plant",
            "ಮನಿ ಪ್ಲಾಂಟ್",
            "pothos",
            "golden pothos",
            "devil s ivy",
            "devils ivy",
            "devil's ivy",
            "epipremnum aureum",
            "epipremnum"
        ]
    },
    {
        "stem": "ashwagandha",
        "name": "Ashwagandha (Indian Ginseng)",
        "kannada_name": "ಅಶ್ವಗಂಧ (Ashwagandha)",
        "scientific_name": "Withania somnifera",
        "family": "Nightshade Family (Solanaceae)",
        "category": "Traditional Medicine",
        "role": "Crown jewel of Ayurvedic herbalism. Renowned rasayana (rejuvenator) that relieves stress, enhances stamina, promotes restful sleep, and boosts immunity.",
        "description": "A stout branching perennial shrub growing 35 to 75 cm tall with velvety dull green elliptic leaves, tiny greenish bell flowers, and bright red-orange berries enclosed in papery calyxes.",
        "common_issues": [
            "Shoot Blight",
            "Seedling Rot",
            "Mites & Aphids"
        ],
        "problem_cause": "Excess soil moisture in clay soils causes fungal root collar rot.",
        "remedies": [
            "Plant strictly on raised beds in sandy loam soil with excellent drainage.",
            "Apply Trichoderma bio-compost to soil before sowing seeds.",
            "Spray mild neem oil (5ml/L) for foliar sucking insects."
        ],
        "precautions": [
            "Requires dry tropical weather and bright sunshine; avoid rainy waterlogging.",
            "Harvest roots at 5 to 6 months maturity when berries turn red and leaves dry.",
            "Dry roots thoroughly in shade before powdering."
        ],
        "aliases": [
            "ashwagandha",
            "ಅಶ್ವಗಂಧ",
            "indian ginseng",
            "withania somnifera"
        ]
    },
    {
        "stem": "giloy",
        "name": "Giloy / Guduchi (Amrutavalli)",
        "kannada_name": "ಅಮೃತಬಳ್ಳಿ (Amrutavalli)",
        "scientific_name": "Tinospora cordifolia",
        "family": "Menispermaceae",
        "category": "Traditional Medicine",
        "role": "Known as 'Amrita' (root of immortality) in Ayurveda. Famous climbing medicinal vine prepared as kadha juice to boost immune strength, fight chronic fevers, and detoxify the body.",
        "description": "A large, deciduous climbing herbaceous shrub with succulent corky bark, heart-shaped membranous leaves, and aerial roots hanging down from host trees.",
        "common_issues": [
            "Fungal Leaf Blight",
            "Caterpillars",
            "Stem Rot in Overwatering"
        ],
        "problem_cause": "Excessive continuous dampness in deep shade can cause soft fungal leaf mold.",
        "remedies": [
            "Giloy is extraordinarily hardy; reduce watering and move to sunny trellis.",
            "Spray mild neem extract if leaf-eating insects chew heart leaves.",
            "Prune overcrowded shoots to stimulate vigorous new fleshy medicinal vines."
        ],
        "precautions": [
            "Best grown climbing up a living Neem tree (Neem Giloy possesses highest medicinal value).",
            "Can survive months without water due to succulent moisture-storing stems.",
            "Harvest pencil-thick mature vines for preparing immune-boosting decoctions."
        ],
        "aliases": [
            "giloy",
            "amrutavalli",
            "ಅಮೃತಬಳ್ಳಿ",
            "guduchi",
            "tinospora cordifolia"
        ]
    },
    {
        "stem": "coleus",
        "name": "Coleus (Kannadi Soppu / Painted Nettle)",
        "kannada_name": "ಕನ್ನಡಿ ಸೊಪ್ಪು (Kannadi Soppu / Coleus)",
        "scientific_name": "Plectranthus scutellarioides",
        "family": "Mint Family (Lamiaceae)",
        "category": "Ornamental & Foliage",
        "role": "One of India's most celebrated ornamental foliage plants, treasured for brilliant multicolored leaves featuring vivid magenta, crimson, pink, and bright lime-green borders. Also holds traditional Ayurvedic value for calming fevers and digestive ease.",
        "description": "A bushy herbaceous plant with square stems and opposite, velvety serrated leaves displaying kaleidoscopic patterns of crimson, purple, and green. Thrives in warm, humid climates with bright indirect light or dappled shade.",
        "common_issues": [
            "Downy Mildew",
            "Root Rot / Stem Rot",
            "Mealybugs & Whiteflies",
            "Leggy Growth & Faded Foliage"
        ],
        "problem_cause": "Overwatering or waterlogged soil causes fungal root rot, while poor air circulation under humid conditions leads to foliar downy mildew and brown scorching.",
        "remedies": [
            "Pinch back shoot tips regularly to promote bushy, compact foliage and prevent premature flowering.",
            "Water directly at the root zone in the morning; allow top inch of soil to dry before watering again.",
            "Spray 5 ml cold-pressed neem oil mixed with mild organic liquid soap to eliminate mealybugs and whiteflies.",
            "Provide bright indirect light; intense afternoon summer sun can scorch vivid colored leaves."
        ],
        "precautions": [
            "Ensure container has open bottom drainage holes to prevent soggy root balls.",
            "Protect from extreme dry heat by maintaining moderate ambient humidity.",
            "Inspect the underside of leaves weekly for soft white cottony mealybugs."
        ],
        "aliases": [
            "coleus",
            "painted nettle",
            "painted nettle plant",
            "painted-nettle",
            "coleus plant",
            "kannadi soppu",
            "ಕನ್ನಡಿ ಸೊಪ್ಪು",
            "plectranthus scutellarioides",
            "plectranthus",
            "coleus blumei",
            "solenostemon",
            "mayflower foliage"
        ]
    }
]

SPICE_KNOWLEDGE = EXPANDED_BOTANICAL_KNOWLEDGE

class InvalidPhoto(ValueError):
    pass


def prepare_photo(encoded):
    try:
        raw = base64.b64decode(encoded.split(",", 1)[-1], validate=True)
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as src:
            if src.width * src.height > 20_000_000 or min(src.size) < 160:
                raise InvalidPhoto("Use a photo at least 160 pixels on each side and under 20 megapixels.")
            src.thumbnail((1440, 1440))
            image = ImageOps.exif_transpose(src).convert("RGB")
    except InvalidPhoto:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InvalidPhoto("Choose a readable JPEG, PNG or WebP photo.") from exc
    gray = np.asarray(image.convert("L").resize((192, 192)), dtype=float)
    if gray.std() < 8 or gray.mean() < 20 or gray.mean() > 242:
        raise InvalidPhoto("Too little detail. Use even daylight and fill the frame with the plant.")
    if np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean() < 3:
        raise InvalidPhoto("The photo lacks sharp edges. Focus on the affected leaf and try again.")
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode(), image


def thumbnail(image):
    return np.asarray(image.convert("RGB").resize((32, 32)), dtype=np.float32)


@lru_cache(maxsize=1)
def references():
    photos = {}
    for item in EXPANDED_BOTANICAL_KNOWLEDGE:
        path = ROOT_DIR / "static_build" / "plants" / (item["stem"] + ".jpg")
        if path.is_file():
            with Image.open(path) as photo:
                photos[item["stem"]] = thumbnail(photo)
    return photos


def local_report(image):
    # Similar colours and layout are useful for browsing, never for disease labels.
    sample = thumbnail(image)
    refs = references()
    ranking = sorted((float(np.abs(sample - ref).mean()), stem) for stem, ref in refs.items())
    records = {p["stem"]: p for p in EXPANDED_BOTANICAL_KNOWLEDGE}
    result = dict(source="catalogue", status="Unknown", plant_name="Unidentified plant",
                  diagnosis="Local comparison only. These are visually similar photos. Species and health are unconfirmed.",
                  comparisons=[{"name": records[s]["name"], "stem": s} for _, s in ranking[:3]])
    if ranking and ranking[0][0] < 2:
        item = records[ranking[0][1]]
        result.update(plant_name=item["name"], scientific_name=item["scientific_name"],
                      diagnosis="This matches a catalogue photo. A reference image cannot establish the health of your plant.",
                      comparisons=[])
    return result


def probability(entry):
    p = entry["probability"]
    if type(p) not in (int, float) or not 0 <= p <= 1:
        raise ValueError("Invalid model score")
    return p


def candidates(result, key):
    items = (result.get(key) or {}).get("suggestions", [])
    ranked = sorted(items, key=probability, reverse=True)
    return [{"name": i["name"].strip()[:150], "score": probability(i)}
            for i in ranked[:3] if i["name"].strip() and probability(i) >= .05]


def clear_leader(items, minimum):
    return bool(items and items[0]["score"] >= minimum and
                (len(items) == 1 or items[0]["score"] - items[1]["score"] >= .20))


def interpret(result):
    report = dict(source="Plant.id", plant_name="Unidentified plant", status="Unknown",
                  diagnosis="Plant material is unclear. Photograph a single plant against a plain background.")
    plant = result["is_plant"]
    if probability(plant) < .8 or plant.get("binary") is not True:
        return report
    species = candidates(result, "classification")
    report["candidates"] = species
    if clear_leader(species, .70):
        name = species[0]["name"]
        record = next((p for p in EXPANDED_BOTANICAL_KNOWLEDGE
                       if p["scientific_name"].casefold() == name.casefold()), {})
        report.update(plant_name=record.get("name", name), scientific_name=name,
                      confidence=round(100 * species[0]["score"], 1))
    report["diagnosis"] = "Health is inconclusive. Try a focused photo showing the affected area and adjacent healthy tissue."
    health = result.get("is_healthy")
    if not health:
        return report
    score = probability(health)
    diseases = candidates(result, "disease")
    if score >= .85 and health.get("binary") is True and not clear_leader(diseases, .70):
        report.update(status="Healthy", diagnosis="No clear signs of damage in this view. Inspect both sides of the leaves and monitor any changes.")
    elif score <= .20 and health.get("binary") is False:
        if clear_leader(diseases, .70) and diseases[0]["name"].lower() not in ("unknown", "healthy", "other"):
            top = diseases[0]
            report.update(status="Possible issue", condition=top["name"],
                          condition_score=round(top["score"] * 100, 1),
                          diagnosis="Check other leaves for the same pattern. Confirm the cause with a local horticulturist before choosing a treatment.")
        else:
            report["diagnosis"] = "Possible stress, but the cause is unclear. Check the leaf undersides, stem and soil moisture."
    return report


class AnalysisUnavailable(Exception):
    pass


async def analyze_plant(image_base64: str, plant_name: str = "", *, use_cloud=False):
    encoded, image = await asyncio.to_thread(prepare_photo, image_base64)
    if not use_cloud:
        report = await asyncio.to_thread(local_report, image)
    else:
        key = os.getenv("PLANT_ID_API_KEY", "").strip()
        if not key:
            raise AnalysisUnavailable
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post("https://plant.id/api/v3/identification",
                    headers={"Api-Key": key}, json={"images": [encoded], "health": "all"})
                response.raise_for_status()
                report = interpret(response.json()["result"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            logger.warning("Plant.id unavailable (%s)", type(exc).__name__)
            raise AnalysisUnavailable from exc
    # The user's label is a note, never evidence for a prediction.
    return {**report, "user_label": plant_name.strip()[:150], "health_score": None,
            "image_base64": "data:image/jpeg;base64," + encoded}
