from datetime import datetime, timezone, timedelta
"""Public facility discovery and reviews, plus agency-only facility management."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict

from app.database.connection import get_db
from app.dependencies.agency import get_current_agency
from app.dependencies.auth import get_current_agent_member
from app.dependencies.auth import require_user
from app.dependencies.facility import get_agency_facility
from app.models.agency import Agency
from app.models.agency_member import AgencyMember
from app.models.facility import Facility
from app.models.facility_category import FacilityCategory
from app.models.rating import Rating
from app.models.report import Report
from app.schemas.facility import (
    FacilityCategoryResponse, FacilityCreate, FacilityUpdate, FacilityResponse,
    FacilityListResponse, FacilityPhotoResponse, FacilityStatus
)
from app.services import facility_service, file_service

router = APIRouter(
    tags=["Facilities"]
)


# ==========================================
# Public Citizen Facility Endpoints (/facilities)
# ==========================================

class FacilityOut(BaseModel):
    """Public facility details, including any active grievance summary."""

    model_config = ConfigDict(from_attributes=True)

    facility_id: int
    facility_name: str
    category_id: int
    category_name: Optional[str] = None
    latitude: float
    longitude: float
    address: str
    status: str
    agency_name: Optional[str] = None
    photo_url: Optional[str] = None
    additional_notes: Optional[str] = None
    has_active_report: bool = False
    active_report_id: Optional[int] = None
    active_report_title: Optional[str] = None
    active_report_status: Optional[str] = None
    distance_km: Optional[float] = None
    distance_label: Optional[str] = None
    rating: Optional[float] = None
    rating_count: int = 0


class LocationSuggestion(BaseModel):
    """Autocomplete suggestions for location search."""

    label: str
    address: str
    latitude: float
    longitude: float


CATEGORY_SLUG_MAP = {
    "dustbin": 1,
    "toilet": 2,
    "water": 3,
    "water_point": 3,
    "drinking_water": 3,
    "parking": 4,
}

KOLKATA_PRESET_LANDMARKS = [

    # ==========================================
    # CENTRAL KOLKATA
    # ==========================================
    {"label": "Esplanade", "address": "Esplanade, Dharmatala, Kolkata, West Bengal", "latitude": 22.5649, "longitude": 88.3512},
    {"label": "Park Street", "address": "Park Street, Kolkata, West Bengal", "latitude": 22.5511, "longitude": 88.3524},
    {"label": "New Market", "address": "New Market, Lindsay Street, Kolkata, West Bengal", "latitude": 22.5603, "longitude": 88.3531},
    {"label": "B.B.D. Bagh (Dalhousie)", "address": "B.B.D. Bagh, Kolkata, West Bengal", "latitude": 22.5714, "longitude": 88.3484},
    {"label": "Maidan", "address": "Maidan, Kolkata, West Bengal", "latitude": 22.5528, "longitude": 88.3435},
    {"label": "Victoria Memorial", "address": "Victoria Memorial, Queens Way, Kolkata, West Bengal", "latitude": 22.5448, "longitude": 88.3426},
    {"label": "Chandni Chowk", "address": "Chandni Chowk, Kolkata, West Bengal", "latitude": 22.5668, "longitude": 88.3535},
    {"label": "Bowbazar", "address": "Bowbazar, Central Avenue, Kolkata, West Bengal", "latitude": 22.5698, "longitude": 88.3592},
    {"label": "Burrabazar", "address": "Burrabazar, Kolkata, West Bengal", "latitude": 22.5786, "longitude": 88.3526},
    {"label": "College Street", "address": "College Street, Kolkata, West Bengal", "latitude": 22.5744, "longitude": 88.3629},
    {"label": "Taltala", "address": "Taltala, Kolkata, West Bengal", "latitude": 22.5595, "longitude": 88.3600},
    {"label": "Moulali", "address": "Moulali, Kolkata, West Bengal", "latitude": 22.5600, "longitude": 88.3670},
    {"label": "Sealdah Station", "address": "Sealdah, Rajabazar, Kolkata, West Bengal", "latitude": 22.5680, "longitude": 88.3711},
    {"label": "Entally", "address": "Entally, Kolkata, West Bengal", "latitude": 22.5567, "longitude": 88.3728},
    {"label": "Ripon Street", "address": "Ripon Street, Kolkata, West Bengal", "latitude": 22.5510, "longitude": 88.3570},
    {"label": "Mullick Bazar", "address": "Mullick Bazar, Park Street Area, Kolkata, West Bengal", "latitude": 22.5491, "longitude": 88.3638},
    {"label": "Park Circus", "address": "Park Circus, Kolkata, West Bengal", "latitude": 22.5433, "longitude": 88.3679},
    {"label": "Camac Street", "address": "Camac Street, Elgin, Kolkata, West Bengal", "latitude": 22.5469, "longitude": 88.3536},
    {"label": "Shakespeare Sarani (Theatre Road)", "address": "Shakespeare Sarani, Kolkata, West Bengal", "latitude": 22.5442, "longitude": 88.3551},
    {"label": "Elgin Road", "address": "Elgin Road, Kolkata, West Bengal", "latitude": 22.5410, "longitude": 88.3530},
    {"label": "Minto Park", "address": "Minto Park, AJC Bose Road, Kolkata, West Bengal", "latitude": 22.5415, "longitude": 88.3515},
    {"label": "AJC Bose Road", "address": "AJC Bose Road, Kolkata, West Bengal", "latitude": 22.5460, "longitude": 88.3650},
    {"label": "Hastings", "address": "Hastings, Kolkata, West Bengal", "latitude": 22.5484, "longitude": 88.3292},

    # ==========================================
    # NORTH KOLKATA
    # ==========================================
    {"label": "Shyambazar", "address": "Shyambazar 5-Point Crossing, Kolkata, West Bengal", "latitude": 22.6015, "longitude": 88.3732},
    {"label": "Hatibagan", "address": "Hatibagan, Bidhan Sarani, Kolkata, West Bengal", "latitude": 22.5947, "longitude": 88.3694},
    {"label": "Bagbazar", "address": "Bagbazar, North Kolkata, West Bengal", "latitude": 22.6046, "longitude": 88.3662},
    {"label": "Sovabazar", "address": "Sovabazar, North Kolkata, West Bengal", "latitude": 22.5965, "longitude": 88.3653},
    {"label": "Ahiritola", "address": "Ahiritola, North Kolkata, West Bengal", "latitude": 22.5970, "longitude": 88.3580},
    {"label": "Jorasanko", "address": "Jorasanko, North Kolkata, West Bengal", "latitude": 22.5850, "longitude": 88.3587},
    {"label": "Girish Park", "address": "Girish Park, Chittaranjan Avenue, Kolkata, West Bengal", "latitude": 22.5866, "longitude": 88.3631},
    {"label": "Maniktala", "address": "Maniktala, Kolkata, West Bengal", "latitude": 22.5863, "longitude": 88.3765},
    {"label": "Ultadanga", "address": "Ultadanga, Kolkata, West Bengal", "latitude": 22.5936, "longitude": 88.3879},
    {"label": "Chitpur (Kolkata Station)", "address": "Kolkata Railway Station, Chitpur, Kolkata, West Bengal", "latitude": 22.6012, "longitude": 88.3818},
    {"label": "Belgachia", "address": "Belgachia, Kolkata, West Bengal", "latitude": 22.6064, "longitude": 88.3855},
    {"label": "Paikpara", "address": "Paikpara, Kolkata, West Bengal", "latitude": 22.6138, "longitude": 88.3792},
    {"label": "Cossipore", "address": "Cossipore, North Kolkata, West Bengal", "latitude": 22.6203, "longitude": 88.3725},
    {"label": "Sinthee", "address": "Sinthee More, B.T. Road, Kolkata, West Bengal", "latitude": 22.6288, "longitude": 88.3779},

    # ==========================================
    # EAST KOLKATA
    # ==========================================
    {"label": "Phoolbagan", "address": "Phoolbagan, Kolkata, West Bengal", "latitude": 22.5721, "longitude": 88.3917},
    {"label": "Kankurgachi", "address": "Kankurgachi, Kolkata, West Bengal", "latitude": 22.5784, "longitude": 88.3894},
    {"label": "Beleghata", "address": "Beleghata, Kolkata, West Bengal", "latitude": 22.5638, "longitude": 88.3935},
    {"label": "Tangra", "address": "Tangra, East Kolkata, West Bengal", "latitude": 22.5539, "longitude": 88.3891},
    {"label": "Topsia", "address": "Topsia, E.M. Bypass, Kolkata, West Bengal", "latitude": 22.5398, "longitude": 88.3854},
    {"label": "Tiljala", "address": "Tiljala, Kolkata, West Bengal", "latitude": 22.5325, "longitude": 88.3815},
    {"label": "Chingrighata", "address": "Chingrighata, E.M. Bypass, Kolkata, West Bengal", "latitude": 22.5570, "longitude": 88.4020},
    {"label": "Science City", "address": "Science City, E.M. Bypass, Kolkata, West Bengal", "latitude": 22.5392, "longitude": 88.3958},
    {"label": "EM Bypass", "address": "Eastern Metropolitan Bypass, Kolkata, West Bengal", "latitude": 22.5330, "longitude": 88.4010},
    {"label": "Chowbaga", "address": "Chowbaga, East Kolkata, West Bengal", "latitude": 22.5350, "longitude": 88.4170},
    {"label": "Ruby / Anandapur", "address": "Ruby General Hospital Crossing, E.M. Bypass, Kolkata, West Bengal", "latitude": 22.5133, "longitude": 88.4017},

    # ==========================================
    # SOUTH & SOUTH-EAST KOLKATA
    # ==========================================
    {"label": "Bhowanipore", "address": "Bhowanipore, Kolkata, West Bengal", "latitude": 22.5326, "longitude": 88.3456},
    {"label": "Hazra", "address": "Hazra More, Kalighat, Kolkata, West Bengal", "latitude": 22.5238, "longitude": 88.3469},
    {"label": "Kalighat", "address": "Kalighat, Kolkata, West Bengal", "latitude": 22.5195, "longitude": 88.3444},
    {"label": "Ballygunge", "address": "Ballygunge, Kolkata, West Bengal", "latitude": 22.5288, "longitude": 88.3650},
    {"label": "Gariahat", "address": "Gariahat Crossing, Kolkata, West Bengal", "latitude": 22.5176, "longitude": 88.3655},
    {"label": "Rashbehari Avenue", "address": "Rashbehari Avenue, Kolkata, West Bengal", "latitude": 22.5180, "longitude": 88.3500},
    {"label": "Deshapriya Park", "address": "Deshapriya Park, Kolkata, West Bengal", "latitude": 22.5160, "longitude": 88.3520},
    {"label": "Hindustan Park", "address": "Hindustan Park, Gariahat, Kolkata, West Bengal", "latitude": 22.5150, "longitude": 88.3620},
    {"label": "Golpark", "address": "Golpark, Gariahat Road, Kolkata, West Bengal", "latitude": 22.5122, "longitude": 88.3664},
    {"label": "Southern Avenue", "address": "Southern Avenue, Kolkata, West Bengal", "latitude": 22.5125, "longitude": 88.3570},
    {"label": "Rabindra Sarobar", "address": "Rabindra Sarobar, Southern Avenue, Kolkata, West Bengal", "latitude": 22.5060, "longitude": 88.3480},
    {"label": "Lake Gardens", "address": "Lake Gardens, Kolkata, West Bengal", "latitude": 22.5056, "longitude": 88.3526},
    {"label": "Dhakuria", "address": "Dhakuria, Kolkata, West Bengal", "latitude": 22.5074, "longitude": 88.3668},
    {"label": "Jodhpur Park", "address": "Jodhpur Park, Kolkata, West Bengal", "latitude": 22.5042, "longitude": 88.3642},
    {"label": "Alipore", "address": "Alipore, Kolkata, West Bengal", "latitude": 22.5300, "longitude": 88.3324},
    {"label": "Chetla", "address": "Chetla, Kolkata, West Bengal", "latitude": 22.5165, "longitude": 88.3348},
    {"label": "New Alipore", "address": "New Alipore, Kolkata, West Bengal", "latitude": 22.5096, "longitude": 88.3325},
    {"label": "Tollygunge", "address": "Tollygunge, Kolkata, West Bengal", "latitude": 22.4953, "longitude": 88.3455},
    {"label": "Golf Green", "address": "Golf Green, Jadavpur, Kolkata, West Bengal", "latitude": 22.4945, "longitude": 88.3585},
    {"label": "Jadavpur", "address": "Jadavpur 8B, Kolkata, West Bengal", "latitude": 22.4988, "longitude": 88.3714},
    {"label": "Bijoygarh", "address": "Bijoygarh, Jadavpur, Kolkata, West Bengal", "latitude": 22.4900, "longitude": 88.3650},
    {"label": "Kasba", "address": "Kasba, Kolkata, West Bengal", "latitude": 22.5182, "longitude": 88.3845},
    {"label": "Garfa", "address": "Garfa, Kolkata, West Bengal", "latitude": 22.5015, "longitude": 88.3852},
    {"label": "Santoshpur", "address": "Santoshpur, Kolkata, West Bengal", "latitude": 22.4910, "longitude": 88.3830},
    {"label": "Mukundapur", "address": "Mukundapur, E.M. Bypass, Kolkata, West Bengal", "latitude": 22.4912, "longitude": 88.4038},
    {"label": "Baghajatin", "address": "Baghajatin, Kolkata, West Bengal", "latitude": 22.4828, "longitude": 88.3752},
    {"label": "Naktala", "address": "Naktala, Kolkata, West Bengal", "latitude": 22.4785, "longitude": 88.3665},
    {"label": "Netaji Nagar", "address": "Netaji Nagar, Kolkata, West Bengal", "latitude": 22.4770, "longitude": 88.3570},
    {"label": "Bansdroni", "address": "Bansdroni, Kolkata, West Bengal", "latitude": 22.4735, "longitude": 88.3578},
    {"label": "Kudghat", "address": "Kudghat, Tollygunge, Kolkata, West Bengal", "latitude": 22.4832, "longitude": 88.3492},
    {"label": "Regent Park", "address": "Regent Park, Tollygunge, Kolkata, West Bengal", "latitude": 22.4848, "longitude": 88.3554},
    {"label": "Garia", "address": "Garia More, Kolkata, West Bengal", "latitude": 22.4660, "longitude": 88.3928},
    {"label": "Baishnabghata", "address": "Baishnabghata, Garia, Kolkata, West Bengal", "latitude": 22.4760, "longitude": 88.3830},
    {"label": "Patuli", "address": "Baishnabghata Patuli Township, Kolkata, West Bengal", "latitude": 22.4738, "longitude": 88.3905},
    {"label": "New Garia (Kavi Subhash)", "address": "New Garia, Kolkata, West Bengal", "latitude": 22.4718, "longitude": 88.4024},

    # ==========================================
    # SOUTH-WEST KOLKATA (PORT, BEHALA & JOKA)
    # ==========================================
    {"label": "Kidderpore", "address": "Kidderpore, Kolkata, West Bengal", "latitude": 22.5368, "longitude": 88.3218},
    {"label": "Khidirpur Dock", "address": "Khidirpur Dock, Kolkata, West Bengal", "latitude": 22.5420, "longitude": 88.3070},
    {"label": "Mominpur", "address": "Mominpur, Kolkata, West Bengal", "latitude": 22.5284, "longitude": 88.3245},
    {"label": "Garden Reach", "address": "Garden Reach, Kolkata, West Bengal", "latitude": 22.5446, "longitude": 88.2942},
    {"label": "Metiabruz", "address": "Metiabruz, Kolkata, West Bengal", "latitude": 22.5372, "longitude": 88.2825},
    {"label": "Majerhat", "address": "Majerhat, Alipore, Kolkata, West Bengal", "latitude": 22.5112, "longitude": 88.3236},
    {"label": "Taratala", "address": "Taratala, Kolkata, West Bengal", "latitude": 22.5092, "longitude": 88.3168},
    {"label": "Parnasree Pally", "address": "Parnasree Pally, Behala, Kolkata, West Bengal", "latitude": 22.5024, "longitude": 88.3038},
    {"label": "Behala Bazar", "address": "Behala Bazar, Diamond Harbour Road, Kolkata, West Bengal", "latitude": 22.5003, "longitude": 88.3176},
    {"label": "Behala Chowrasta", "address": "Behala Chowrasta, Diamond Harbour Road, Kolkata, West Bengal", "latitude": 22.4947, "longitude": 88.3129},
    {"label": "Sakherbazar", "address": "Sakherbazar, Barisha, Behala, Kolkata, West Bengal", "latitude": 22.4860, "longitude": 88.3050},
    {"label": "Sarsuna", "address": "Sarsuna, Behala, Kolkata, West Bengal", "latitude": 22.4778, "longitude": 88.2954},
    {"label": "Haridevpur", "address": "Haridevpur, Kolkata, West Bengal", "latitude": 22.4770, "longitude": 88.3300},
    {"label": "Thakurpukur", "address": "Thakurpukur Bazar, Diamond Harbour Road, Kolkata, West Bengal", "latitude": 22.4632, "longitude": 88.3075},
    {"label": "Joka", "address": "Joka, Diamond Harbour Road, Kolkata, West Bengal", "latitude": 22.4485, "longitude": 88.3032},
    {"label": "Pailan", "address": "Pailan, Diamond Harbour Road, South 24 Parganas, West Bengal", "latitude": 22.4370, "longitude": 88.3090},

    # ==========================================
    # BIDHANNAGAR / SALT LAKE & VIP ROAD
    # ==========================================
    {"label": "Bidhannagar / Salt Lake", "address": "Bidhannagar (Salt Lake City), Kolkata, West Bengal", "latitude": 22.5840, "longitude": 88.4153},
    {"label": "Salt Lake Sector I", "address": "Sector I, Salt Lake, Bidhannagar, West Bengal", "latitude": 22.5900, "longitude": 88.4070},
    {"label": "Salt Lake Sector II", "address": "Sector II, Salt Lake, Bidhannagar, West Bengal", "latitude": 22.5850, "longitude": 88.4140},
    {"label": "Salt Lake Sector III", "address": "Sector III, Salt Lake, Bidhannagar, West Bengal", "latitude": 22.5760, "longitude": 88.4140},
    {"label": "Salt Lake Sector IV", "address": "Sector IV, Salt Lake, Bidhannagar, West Bengal", "latitude": 22.5720, "longitude": 88.4190},
    {"label": "Salt Lake Sector V", "address": "Sector V, Bidhannagar, Kolkata, West Bengal", "latitude": 22.5726, "longitude": 88.4339},
    {"label": "City Centre Salt Lake", "address": "City Centre, Sector I, Salt Lake, Bidhannagar, West Bengal", "latitude": 22.5880, "longitude": 88.4080},
    {"label": "Karunamoyee (Salt Lake)", "address": "Karunamoyee, Sector II, Salt Lake, Kolkata, West Bengal", "latitude": 22.5835, "longitude": 88.4239},
    {"label": "Bidhannagar Stadium", "address": "Vivekananda Yuba Bharati Krirangan, Salt Lake, West Bengal", "latitude": 22.5690, "longitude": 88.4090},
    {"label": "Duttabad", "address": "Duttabad, Bidhannagar, West Bengal", "latitude": 22.5680, "longitude": 88.4160},
    {"label": "Lake Town", "address": "Lake Town, VIP Road, Kolkata, West Bengal", "latitude": 22.6025, "longitude": 88.4036},
    {"label": "Bangur Avenue", "address": "Bangur Avenue, Kolkata, West Bengal", "latitude": 22.6078, "longitude": 88.4092},
    {"label": "Kestopur", "address": "Kestopur, VIP Road, Kolkata, West Bengal", "latitude": 22.5960, "longitude": 88.4285},
    {"label": "Krishnapur", "address": "Krishnapur, Kolkata, West Bengal", "latitude": 22.6080, "longitude": 88.4320},
    {"label": "Baguiati", "address": "Baguiati, VIP Road, Kolkata, West Bengal", "latitude": 22.6126, "longitude": 88.4308},
    {"label": "Kaikhali", "address": "Kaikhali, VIP Road, Kolkata, West Bengal", "latitude": 22.6310, "longitude": 88.4280},

    # ==========================================
    # NEW TOWN / RAJARHAT
    # ==========================================
    {"label": "New Town (Action Area I)", "address": "Action Area I, New Town, Kolkata, West Bengal", "latitude": 22.5867, "longitude": 88.4754},
    {"label": "New Town (Action Area II)", "address": "Action Area II, New Town, Kolkata, West Bengal", "latitude": 22.6020, "longitude": 88.4660},
    {"label": "Eco Park", "address": "Eco Park, Major Arterial Road, New Town, West Bengal", "latitude": 22.6100, "longitude": 88.4690},
    {"label": "New Town (Action Area III)", "address": "Action Area III, New Town, Kolkata, West Bengal", "latitude": 22.5742, "longitude": 88.5048},
    {"label": "New Town (Action Area IV)", "address": "Action Area IV, New Town, West Bengal", "latitude": 22.5520, "longitude": 88.4950},
    {"label": "Teghoria / Chinar Park", "address": "Chinar Park, Rajarhat Road, Kolkata, West Bengal", "latitude": 22.6238, "longitude": 88.4488},
    {"label": "Hatiara", "address": "Hatiara, Rajarhat, North 24 Parganas, West Bengal", "latitude": 22.6140, "longitude": 88.4550},
    {"label": "Rajarhat Gopalpur", "address": "Rajarhat Gopalpur, North 24 Parganas, West Bengal", "latitude": 22.6300, "longitude": 88.4350},
    {"label": "Rajarhat Chowmatha", "address": "Rajarhat Chowmatha, North 24 Parganas, West Bengal", "latitude": 22.6184, "longitude": 88.5162},

    # ==========================================
    # NORTHERN OUTSKIRTS (NORTH 24 PARGANAS)
    # ==========================================
    {"label": "Dum Dum", "address": "Dum Dum Junction, Kolkata, West Bengal", "latitude": 22.6247, "longitude": 88.4033},
    {"label": "Nagerbazar", "address": "Nagerbazar, Dum Dum, Kolkata, West Bengal", "latitude": 22.6215, "longitude": 88.4148},
    {"label": "Dum Dum Cantonment", "address": "Dum Dum Cantonment, North 24 Parganas, West Bengal", "latitude": 22.6440, "longitude": 88.4140},
    {"label": "Kolkata Airport (CCU)", "address": "Netaji Subhas Chandra Bose International Airport, Dum Dum, Kolkata, West Bengal", "latitude": 22.6547, "longitude": 88.4467},
    {"label": "Birati", "address": "Birati, North Dumdum, North 24 Parganas, West Bengal", "latitude": 22.6625, "longitude": 88.4268},
    {"label": "New Barrackpore", "address": "New Barrackpore, North 24 Parganas, West Bengal", "latitude": 22.6778, "longitude": 88.4362},
    {"label": "Madhyamgram", "address": "Madhyamgram Chowmatha, North 24 Parganas, West Bengal", "latitude": 22.6925, "longitude": 88.4524},
    {"label": "Barasat", "address": "Barasat, North 24 Parganas, West Bengal", "latitude": 22.7200, "longitude": 88.4800},
    {"label": "Baranagar / Dunlop", "address": "Dunlop Crossing, Baranagar, North 24 Parganas, West Bengal", "latitude": 22.6535, "longitude": 88.3788},
    {"label": "Dakshineswar", "address": "Dakshineswar, North 24 Parganas, West Bengal", "latitude": 22.6552, "longitude": 88.3578},
    {"label": "Belgharia", "address": "Belgharia, Kamarhati, North 24 Parganas, West Bengal", "latitude": 22.6654, "longitude": 88.3845},
    {"label": "Kamarhati", "address": "Kamarhati, B.T. Road, North 24 Parganas, West Bengal", "latitude": 22.6765, "longitude": 88.3676},
    {"label": "Agarpara", "address": "Agarpara, Panihati, North 24 Parganas, West Bengal", "latitude": 22.6852, "longitude": 88.3818},
    {"label": "Panihati", "address": "Panihati, North 24 Parganas, West Bengal", "latitude": 22.6940, "longitude": 88.3740},
    {"label": "Sodepur", "address": "Sodepur, Panihati, North 24 Parganas, West Bengal", "latitude": 22.6982, "longitude": 88.3895},
    {"label": "Khardaha", "address": "Khardaha, North 24 Parganas, West Bengal", "latitude": 22.7225, "longitude": 88.3782},
    {"label": "Titagarh", "address": "Titagarh, North 24 Parganas, West Bengal", "latitude": 22.7396, "longitude": 88.3745},
    {"label": "Barrackpore", "address": "Barrackpore, North 24 Parganas, West Bengal", "latitude": 22.7642, "longitude": 88.3698},
    {"label": "North Barrackpore", "address": "North Barrackpore, North 24 Parganas, West Bengal", "latitude": 22.7890, "longitude": 88.3670},
    {"label": "Ichapore", "address": "Ichapore, North Barrackpur, North 24 Parganas, West Bengal", "latitude": 22.8042, "longitude": 88.3712},
    {"label": "Shyamnagar", "address": "Shyamnagar, North 24 Parganas, West Bengal", "latitude": 22.8332, "longitude": 88.3815},
    {"label": "Bhatpara", "address": "Bhatpara, North 24 Parganas, West Bengal", "latitude": 22.8665, "longitude": 88.4012},
    {"label": "Naihati", "address": "Naihati, North 24 Parganas, West Bengal", "latitude": 22.8895, "longitude": 88.4220},
    {"label": "Kanchrapara", "address": "Kanchrapara, North 24 Parganas, West Bengal", "latitude": 22.9448, "longitude": 88.4335},

    # ==========================================
    # SOUTHERN OUTSKIRTS (SOUTH 24 PARGANAS)
    # ==========================================
    {"label": "Kamalgazi", "address": "Kamalgazi, Narendrapur, South 24 Parganas, West Bengal", "latitude": 22.4518, "longitude": 88.4012},
    {"label": "Narendrapur", "address": "Narendrapur, South 24 Parganas, West Bengal", "latitude": 22.4385, "longitude": 88.4025},
    {"label": "Rajpur", "address": "Rajpur, Rajpur Sonarpur, South 24 Parganas, West Bengal", "latitude": 22.4350, "longitude": 88.4150},
    {"label": "Sonarpur", "address": "Sonarpur, Rajpur Sonarpur, South 24 Parganas, West Bengal", "latitude": 22.4215, "longitude": 88.4235},
    {"label": "Subhashgram", "address": "Subhashgram, South 24 Parganas, West Bengal", "latitude": 22.4045, "longitude": 88.4310},
    {"label": "Baruipur", "address": "Baruipur, South 24 Parganas, West Bengal", "latitude": 22.3625, "longitude": 88.4355},
    {"label": "Maheshtala", "address": "Maheshtala, South 24 Parganas, West Bengal", "latitude": 22.5025, "longitude": 88.2485},
    {"label": "Batanagar", "address": "Batanagar, Maheshtala, South 24 Parganas, West Bengal", "latitude": 22.4982, "longitude": 88.2185},
    {"label": "Budge Budge", "address": "Budge Budge, South 24 Parganas, West Bengal", "latitude": 22.4736, "longitude": 88.1739},
    {"label": "Amtala", "address": "Amtala, Diamond Harbour Road, South 24 Parganas, West Bengal", "latitude": 22.3712, "longitude": 88.2738},

    # ==========================================
    # HOWRAH
    # ==========================================
    {"label": "Howrah Station", "address": "Howrah Station Complex, Howrah, West Bengal", "latitude": 22.5829, "longitude": 88.3428},
    {"label": "Howrah Maidan", "address": "Howrah Maidan, Howrah, West Bengal", "latitude": 22.5835, "longitude": 88.3282},
    {"label": "Shibpur", "address": "Shibpur, Howrah, West Bengal", "latitude": 22.5678, "longitude": 88.3185},
    {"label": "Botanical Garden", "address": "Acharya Jagadish Chandra Bose Indian Botanic Garden, Shibpur, Howrah, West Bengal", "latitude": 22.5570, "longitude": 88.2860},
    {"label": "Shalimar", "address": "Shalimar Railway Station, Howrah, West Bengal", "latitude": 22.5568, "longitude": 88.3162},
    {"label": "Ramrajatala", "address": "Ramrajatala, Howrah, West Bengal", "latitude": 22.5780, "longitude": 88.3090},
    {"label": "Santragachi", "address": "Santragachi, Howrah, West Bengal", "latitude": 22.5832, "longitude": 88.2835},
    {"label": "Baksara", "address": "Baksara, Howrah, West Bengal", "latitude": 22.5880, "longitude": 88.3030},
    {"label": "Dasnagar", "address": "Dasnagar, Howrah, West Bengal", "latitude": 22.6020, "longitude": 88.3120},
    {"label": "Salkia", "address": "Salkia, Howrah, West Bengal", "latitude": 22.6012, "longitude": 88.3442},
    {"label": "Liluah", "address": "Liluah, Howrah, West Bengal", "latitude": 22.6218, "longitude": 88.3415},
    {"label": "Belur (Belur Math)", "address": "Belur, Howrah, West Bengal", "latitude": 22.6325, "longitude": 88.3562},
    {"label": "Bally Jagachha", "address": "Bally Jagachha, Howrah, West Bengal", "latitude": 22.6270, "longitude": 88.3350},
    {"label": "Bally", "address": "Bally, Howrah, West Bengal", "latitude": 22.6485, "longitude": 88.3412},
    {"label": "Bankra", "address": "Bankra, Howrah, West Bengal", "latitude": 22.5990, "longitude": 88.2820},
    {"label": "Andul", "address": "Andul, Howrah, West Bengal", "latitude": 22.5785, "longitude": 88.2345},
    {"label": "Domjur", "address": "Domjur, Howrah, West Bengal", "latitude": 22.6352, "longitude": 88.2195},
    {"label": "Uluberia", "address": "Uluberia, Howrah, West Bengal", "latitude": 22.4692, "longitude": 88.1065},

    # ==========================================
    # HOOGHLY METROPOLITAN EXTENSIONS
    # ==========================================
    {"label": "Uttarpara", "address": "Uttarpara Kotrung, Hooghly, West Bengal", "latitude": 22.6655, "longitude": 88.3472},
    {"label": "Dankuni", "address": "Dankuni, Hooghly, West Bengal", "latitude": 22.6810, "longitude": 88.2971},
    {"label": "Konnagar", "address": "Konnagar, Hooghly, West Bengal", "latitude": 22.7015, "longitude": 88.3468},
    {"label": "Rishra", "address": "Rishra, Hooghly, West Bengal", "latitude": 22.7235, "longitude": 88.3492},
    {"label": "Serampore", "address": "Serampore, Hooghly, West Bengal", "latitude": 22.7525, "longitude": 88.3422},
    {"label": "Baidyabati", "address": "Baidyabati, Hooghly, West Bengal", "latitude": 22.7895, "longitude": 88.3278},
    {"label": "Bhadreswar", "address": "Bhadreswar, Hooghly, West Bengal", "latitude": 22.8315, "longitude": 88.3452},
    {"label": "Chandannagar", "address": "Chandannagar, Hooghly, West Bengal", "latitude": 22.8670, "longitude": 88.3675},
    {"label": "Chinsurah (Hooghly)", "address": "Hugli-Chuchura, Hooghly, West Bengal", "latitude": 22.8985, "longitude": 88.3935},
    {"label": "Bandel", "address": "Bandel, Hooghly, West Bengal", "latitude": 22.9285, "longitude": 88.3782},

    # ==========================================
    # NORTHERN EDGE (NADIA)
    # ==========================================
    {"label": "Kalyani", "address": "Kalyani, Nadia, West Bengal", "latitude": 22.9751, "longitude": 88.4345},
]


@router.get("/facilities/locations/suggest", response_model=List[LocationSuggestion])
def suggest_locations(
    q: Optional[str] = Query(None, description="Search term for location suggestions"),
    db: Session = Depends(get_db)
):
    """Return autocomplete suggestions for locations based on registered facilities and Kolkata landmarks."""
    search = (q or "").strip().lower()
    seen_labels = set()
    suggestions: List[LocationSuggestion] = []

    # 1. First check matching preset prominent landmarks
    for landmark in KOLKATA_PRESET_LANDMARKS:
        if not search or search in landmark["label"].lower() or search in landmark["address"].lower():
            if landmark["label"] not in seen_labels:
                seen_labels.add(landmark["label"])
                suggestions.append(LocationSuggestion(**landmark))

    # 2. Query distinct facility addresses from database
    fac_query = db.query(Facility.address, Facility.latitude, Facility.longitude).filter(
        Facility.latitude.isnot(None),
        Facility.longitude.isnot(None)
    )
    if search:
        fac_query = fac_query.filter(
            (Facility.address.ilike(f"%{search}%")) | (Facility.facility_name.ilike(f"%{search}%"))
        )
    facility_records = fac_query.all()

    for addr, lat, lng in facility_records:
        if not addr:
            continue
        label = addr.split(",")[0].strip()
        if label not in seen_labels and lat is not None and lng is not None:
            seen_labels.add(label)
            suggestions.append(LocationSuggestion(
                label=label,
                address=addr,
                latitude=float(lat),
                longitude=float(lng)
            ))
        if len(suggestions) >= 12:
            break

    return suggestions[:10]


def _rating_stats_map(db: Session, facility_ids: List[int]) -> dict[int, tuple[float, int]]:
    """Fetch rounded average rating and review count per facility in a single grouped query."""
    if not facility_ids:
        return {}
    rows = (
        db.query(
            Rating.facility_id,
            func.avg(Rating.rating),
            func.count(Rating.rating_id),
        )
        .filter(Rating.facility_id.in_(facility_ids))
        .group_by(Rating.facility_id)
        .all()
    )
    return {
        fid: (round(float(avg_val), 1), int(cnt))
        for fid, avg_val, cnt in rows
        if avg_val is not None
    }


def _serialize_public_facility(
    f: Facility,
    rating_stats: dict[int, tuple[float, int]],
    dist_km: Optional[float] = None,
) -> dict:
    """Serialize a public facility record with optional distance and aggregated rating stats."""
    cat = f.category
    agency = cat.agency if cat else None
    avg_rating, rating_count = rating_stats.get(f.facility_id, (None, 0))

    dist_label = None
    rounded_dist = None
    if dist_km is not None:
        rounded_dist = round(dist_km, 3)
        dist_label = f"{int(round(dist_km * 1000))} m" if dist_km < 1.0 else f"{dist_km:.2f} km"

    return {
        "facility_id": f.facility_id,
        "facility_name": f.facility_name,
        "category_id": f.category_id,
        "category_name": cat.category_name.lower() if cat else "facility",
        "latitude": float(f.latitude) if f.latitude is not None else 0.0,
        "longitude": float(f.longitude) if f.longitude is not None else 0.0,
        "address": f.address,
        "status": f.status,
        "agency_name": agency.agency_name if agency else "KMC Department",
        "photo_url": f.photo_url,
        "additional_notes": f.additional_notes,
        "distance_km": rounded_dist,
        "distance_label": dist_label,
        "rating": avg_rating,
        "rating_count": rating_count,
    }


@router.get("/facilities", response_model=List[FacilityOut])
@router.get("/facilities/", response_model=List[FacilityOut])
def list_facilities(
    category_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    latitude: Optional[float] = Query(None),
    longitude: Optional[float] = Query(None),
    radius_km: Optional[float] = Query(1.0),
    db: Session = Depends(get_db)
):
    """List public facilities, optionally filtered by category and 1 km radius via Haversine SQL formula."""
    target_cat_id = category_id
    if not target_cat_id and category and category.lower() != "all":
        target_cat_id = CATEGORY_SLUG_MAP.get(category.lower())

    # When user location coordinates are provided, compute distance in SQL using Haversine formula
    if latitude is not None and longitude is not None:
        effective_radius = radius_km if radius_km is not None and radius_km > 0 else 1.0
        haversine_sql = text("""
            SELECT f.facility_id,
                   (6371 * acos(
                       LEAST(1.0, GREATEST(-1.0,
                           cos(radians(:user_lat)) * cos(radians(f.latitude)) *
                           cos(radians(f.longitude) - radians(:user_lng)) +
                           sin(radians(:user_lat)) * sin(radians(f.latitude))
                       ))
                   )) AS distance_km
            FROM facilities f
            WHERE f.latitude IS NOT NULL AND f.longitude IS NOT NULL
              AND (:cat_id IS NULL OR f.category_id = :cat_id)
            HAVING distance_km <= :radius_km
            ORDER BY distance_km ASC
        """)
        rows = db.execute(
            haversine_sql,
            {
                "user_lat": latitude,
                "user_lng": longitude,
                "cat_id": target_cat_id,
                "radius_km": effective_radius
            }
        ).fetchall()

        if not rows:
            return []

        facility_ids = [r[0] for r in rows]
        dist_map = {r[0]: float(r[1]) for r in rows}
        rating_stats = _rating_stats_map(db, facility_ids)

        facilities = db.query(Facility).filter(Facility.facility_id.in_(facility_ids)).all()
        fac_by_id = {f.facility_id: f for f in facilities}

        return [
            _serialize_public_facility(fac_by_id[fid], rating_stats, dist_map.get(fid, 0.0))
            for fid in facility_ids
            if fid in fac_by_id
        ]

    # When user location is not specified, return all available facilities in the project
    query = db.query(Facility)
    if target_cat_id:
        query = query.filter(Facility.category_id == target_cat_id)
    facilities = query.all()
    rating_stats = _rating_stats_map(db, [f.facility_id for f in facilities])

    return [_serialize_public_facility(f, rating_stats) for f in facilities]


class PublicCategoryResponse(BaseModel):
    """Category labels and handling-agency data exposed to public clients."""

    category_id: int
    category_name: str
    display_name: str
    agency_name: Optional[str] = None
    handling_agency: Optional[int] = None


@router.get("/facilities/categories", response_model=List[PublicCategoryResponse])
def get_public_categories(db: Session = Depends(get_db)):
    """List public facility categories; called by frontend UserRecommendationPage."""
    categories = db.query(FacilityCategory).order_by(FacilityCategory.category_id).all()
    result = []
    display_labels = {
        "DUSTBIN": "Dustbin / Waste Bin",
        "WATER_POINT": "Drinking Water Point",
        "TOILET": "Public Toilet / Restroom",
        "PARKING": "Parking Spot / Zone",
    }
    for c in categories:
        c_name = c.category_name.upper()
        display = display_labels.get(c_name, c.category_name.replace("_", " ").title())
        agency = c.agency
        result.append({
            "category_id": c.category_id,
            "category_name": c.category_name,
            "display_name": display,
            "agency_name": agency.agency_name if agency else None,
            "handling_agency": c.handling_agency,
        })
    return result


@router.get("/facilities/{facility_id}", response_model=FacilityOut)
def get_public_facility(facility_id: int, db: Session = Depends(get_db)):
    """Return public facility details; called by FacilityDetailsPage and ReportIssuePage."""
    f = db.query(Facility).filter(Facility.facility_id == facility_id).first()
    if not f:
        raise HTTPException(status_code=404, detail=f"Facility #{facility_id} not found")
    cat = f.category
    agency = cat.agency if cat else None
    active_report = db.query(Report).filter(
        Report.facility_id == f.facility_id,
        Report.status.in_(["PENDING", "UNDER_INVESTIGATION"])
    ).order_by(Report.report_id.desc()).first()

    one_day_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
    recent_rejected = None
    if not active_report:
        recent_rejected = db.query(Report).filter(
            Report.facility_id == f.facility_id,
            Report.status == "REJECTED",
            Report.resolved_at >= one_day_ago
        ).order_by(Report.report_id.desc()).first()

    target_report = active_report or recent_rejected
    rating_stats = _rating_stats_map(db, [f.facility_id])
    payload = _serialize_public_facility(f, rating_stats)
    payload.update({
        "has_active_report": target_report is not None,
        "active_report_id": target_report.report_id if target_report else None,
        "active_report_title": target_report.title if target_report else None,
        "active_report_status": target_report.status if target_report else None,
    })
    return payload


# ==========================================
# Agency Portal Facility Endpoints (/agencies/facilities)
# ==========================================

def _facility_error(exc: ValueError) -> HTTPException:
    """Translate facility-service write errors into corresponding HTTP errors."""
    if isinstance(exc, facility_service.FacilityNotFound):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, facility_service.FacilityConflict):
        return HTTPException(status_code=409, detail=str(exc))
    return HTTPException(status_code=422, detail=str(exc))


WRITE_ERRORS = (
    facility_service.FacilityNotFound,
    facility_service.FacilityConflict,
    facility_service.InvalidFacility
)


@router.get("/agencies/facilities/categories", response_model=list[FacilityCategoryResponse])
def get_facility_categories(
    agency: Agency = Depends(get_current_agency),
    db: Session = Depends(get_db)
):
    """List agency-managed categories for AddFacilityPage, EditFacilityPage, and FacilityManagementPage."""
    return facility_service.get_categories(db, agency.agency_id)


@router.post("/agencies/facilities/photos", response_model=FacilityPhotoResponse, status_code=201)
async def upload_facility_photo(
    photo: UploadFile = File(...),
    agency: Agency = Depends(get_current_agency)
):
    """Upload an agency facility photo; called by AddFacilityPage and EditFacilityPage."""
    try:
        url = await file_service.save_facility_photo(photo, agency.agency_id)
    except file_service.ImageTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except file_service.InvalidImage as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return FacilityPhotoResponse(photo_url=url)


@router.get("/agencies/facilities", response_model=FacilityListResponse)
def get_facilities(
    search: str | None = Query(default=None, max_length=150),
    category_id: int | None = Query(default=None, gt=0),
    status: FacilityStatus | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    mine: bool = Query(default=False, description="Filter to only facilities added by the logged-in agency member"),
    agency: Agency = Depends(get_current_agency),
    agent: AgencyMember = Depends(get_current_agent_member),
    db: Session = Depends(get_db)
):
    """List agency-managed facilities with filters; called by frontend FacilityManagementPage."""
    agent_id = agent.agent_id if mine else None
    return facility_service.list_facilities(
        db, agency.agency_id, search, category_id, status, limit, offset, agent_id=agent_id
    )


@router.post("/agencies/facilities", response_model=FacilityResponse, status_code=201)
def add_facility(
    data: FacilityCreate,
    agency: Agency = Depends(get_current_agency),
    agent: AgencyMember = Depends(get_current_agent_member),
    db: Session = Depends(get_db)
):
    """Create a facility for the signed-in agency and member; called by AddFacilityPage."""
    try:
        return facility_service.create_facility(db, agency, agent, data)
    except WRITE_ERRORS as exc:
        raise _facility_error(exc) from exc


@router.get("/agencies/facilities/{facility_id}", response_model=FacilityResponse)
def get_agency_facility_by_id(facility: Facility = Depends(get_agency_facility)):
    """Return a facility visible to the signed-in agency; called by EditFacilityPage."""
    return facility_service.facility_response(facility)


@router.put("/agencies/facilities/{facility_id}", response_model=FacilityResponse)
def edit_facility(
    data: FacilityUpdate,
    facility: Facility = Depends(get_agency_facility),
    agency: Agency = Depends(get_current_agency),
    db: Session = Depends(get_db)
):
    """Update an agency-managed facility; called by EditFacilityPage."""
    try:
        return facility_service.update_facility(db, agency, facility, data)
    except WRITE_ERRORS as exc:
        raise _facility_error(exc) from exc


@router.delete("/agencies/facilities/{facility_id}", status_code=204)
def delete_facility(
    facility: Facility = Depends(get_agency_facility),
    db: Session = Depends(get_db)
):
    """Delete an agency-managed facility; called by FacilityManagementPage."""
    try:
        facility_service.delete_facility(db, facility)
    except WRITE_ERRORS as exc:
        raise _facility_error(exc) from exc
