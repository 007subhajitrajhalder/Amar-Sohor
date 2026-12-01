import { useEffect, useState, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Search,
  MapPin,
  ChevronDown,
  Navigation,
  Menu,
  X,
  Trash2,
  DoorOpen,
  Car,
  Droplets,
  Mail,
  Phone,
  Sparkles,
  ArrowRight,
  LayoutDashboard,
  LogOut,
  Building2,
  Layers,
  Users,
  Landmark,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useApi } from "../api/useApi";
import { suggestLocationsApi } from "../api/client";

const logo = new URL("../assets/logo.png", import.meta.url).href;
const kolkataBg = new URL("../assets/kolkata-bg.jpg", import.meta.url).href;

function AnimatedCounter({ value, duration = 1600 }) {
  const [displayCount, setDisplayCount] = useState(0);
  const elementRef = useRef(null);
  const hasAnimatedRef = useRef(false);

  useEffect(() => {
    const target = Number(value);
    if (isNaN(target) || value === null || value === undefined) {
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const [entry] = entries;
        if (entry.isIntersecting) {
          // Restart animation when scrolled into view
          let startTimestamp = null;
          const startValue = 0;

          const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            // Ease-out cubic: 1 - (1 - t)^3
            const easeOutProgress = 1 - Math.pow(1 - progress, 3);
            const current = Math.floor(startValue + (target - startValue) * easeOutProgress);
            setDisplayCount(current);

            if (progress < 1) {
              window.requestAnimationFrame(step);
            } else {
              setDisplayCount(target);
            }
          };

          window.requestAnimationFrame(step);
        }
      },
      { threshold: 0.25 }
    );

    const currentElem = elementRef.current;
    if (currentElem) {
      observer.observe(currentElem);
    }

    return () => {
      if (currentElem) {
        observer.unobserve(currentElem);
      }
    };
  }, [value, duration]);

  if (value === null || value === undefined) {
    return <span>—</span>;
  }

  return <span ref={elementRef}>{displayCount}</span>;
}

const ABOUT_SLIDES = [
  {
    url: "https://5.imimg.com/data5/SELLER/Default/2025/2/486095262/LF/DS/JX/5315025/public-litter-bins.jpeg",
    label: "Dustbins",
  },
  {
    url: "https://static.vecteezy.com/system/resources/thumbnails/070/255/438/small/smiling-woman-in-business-attire-fills-plastic-bottle-with-water-from-modern-water-cooler-in-bright-office-space-with-large-windows-and-green-plants-creating-refreshing-moment-free-photo.jpeg",
    label: "Water Dispensers",
  },
  {
    url: "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS0jNlEfRWHdLN7SKkh0mVNP1f1ALiCHGg2fC-YMwKtPVO9gYq62JKVi8nZ&s=10",
    label: "Public Restrooms",
  },
  {
    url: "https://images.unsplash.com/photo-1506521781263-d8422e82f27a?auto=format&fit=crop&w=800&q=80",
    label: "Parking Spaces",
  },
];

function parseCoords(text) {
  if (!text) return null;
  const match = text.match(/^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$/);
  if (match) {
    const lat = parseFloat(match[1]);
    const lng = parseFloat(match[2]);
    if (!isNaN(lat) && !isNaN(lng) && lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180) {
      return { lat, lng };
    }
  }
  return null;
}

function HomePage() {
  const navigate = useNavigate();
  const { user, isAuthenticated, logout } = useAuth();
  const stats = useApi("/public/stats");
  const getDashboardPath = () => {
    return "/citizen/dashboard";
  };
  const [showFacilityMenu, setShowFacilityMenu] = useState(false);
  const [selectedFacility, setSelectedFacility] = useState("");
  const [location, setLocation] = useState("");
  const [selectedCoords, setSelectedCoords] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false);
  const locationBoxRef = useRef(null);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [showHeader, setShowHeader] = useState(true);
  const [isScrolled, setIsScrolled] = useState(false);
  const [currentSlide, setCurrentSlide] = useState(0);

  // Click outside listener for suggestions dropdown
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (locationBoxRef.current && !locationBoxRef.current.contains(event.target)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Fetch suggestions when user types
  useEffect(() => {
    if (!showSuggestions) return;
    const timer = setTimeout(async () => {
      try {
        setIsLoadingSuggestions(true);
        const data = await suggestLocationsApi(location);
        setSuggestions(data || []);
      } catch (err) {
        console.error("Failed to load suggestions:", err);
      } finally {
        setIsLoadingSuggestions(false);
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [location, showSuggestions]);

  useEffect(() => {
    let lastScrollY = window.scrollY;

    const handleScroll = () => {
      const currentScrollY = window.scrollY;

      // Update state for opacity when scrolled past 20px
      setIsScrolled(currentScrollY > 20);

      if (currentScrollY <= 20) {
        setShowHeader(true);
      } else if (currentScrollY > lastScrollY) {
        setShowHeader(false);
      } else if (currentScrollY < lastScrollY) {
        setShowHeader(true);
      }

      lastScrollY = currentScrollY;
    };

    window.addEventListener("scroll", handleScroll, {
      passive: true,
    });

    return () => {
      window.removeEventListener("scroll", handleScroll);
    };
  }, []);

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % ABOUT_SLIDES.length);
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  const facilities = [
    {
      name: "Nearest Dustbin",
      icon: Trash2,
    },
    {
      name: "Nearest Toilet",
      icon: DoorOpen,
    },
    {
      name: "Nearest Parking",
      icon: Car,
    },
    {
      name: "Nearest Drinking Water",
      icon: Droplets,
    },
  ];

  const handleFacilitySelect = (facility) => {
    setSelectedFacility(facility.name);
    setShowFacilityMenu(false);
  };

  const handleSelectSuggestion = (suggestion) => {
    setLocation(suggestion.label);
    setSelectedCoords({ lat: suggestion.latitude, lng: suggestion.longitude });
    setShowSuggestions(false);
  };

  const handleCurrentLocation = () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser.");
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const latitude = Number(position.coords.latitude.toFixed(5));
        const longitude = Number(position.coords.longitude.toFixed(5));
        const locStr = `${latitude}, ${longitude}`;

        setLocation(locStr);
        setSelectedCoords({ lat: latitude, lng: longitude });
        setShowSuggestions(false);
      },
      () => {
        alert("Unable to access your current location.");
      }
    );
  };

  const getCategoryQuery = (facilityName) => {
    const map = {
      "Nearest Dustbin": "dustbin",
      "Nearest Toilet": "toilet",
      "Nearest Parking": "parking",
      "Nearest Drinking Water": "water",
    };

    return map[facilityName] || "";
  };

  const handleFindNearby = async () => {
    if (!location.trim()) {
      alert("Please enter your current location.");
      return;
    }

    if (!selectedFacility) {
      alert("Please select a facility.");
      return;
    }

    const category = getCategoryQuery(selectedFacility);

    if (!category) {
      alert("This facility is not mapped to the map view yet.");
      return;
    }

    let lat = selectedCoords?.lat;
    let lng = selectedCoords?.lng;

    if (lat == null || lng == null) {
      const parsed = parseCoords(location);
      if (parsed) {
        lat = parsed.lat;
        lng = parsed.lng;
      } else {
        const match = suggestions.find(s => s.label.toLowerCase() === location.trim().toLowerCase()) || suggestions[0];
        if (match) {
          lat = match.latitude;
          lng = match.longitude;
        } else {
          try {
            const fetched = await suggestLocationsApi(location.trim());
            if (fetched && fetched.length > 0) {
              lat = fetched[0].latitude;
              lng = fetched[0].longitude;
            }
          } catch (e) {
            console.error(e);
          }
        }
      }
    }

    const qs = new URLSearchParams({
      category,
      location: location.trim(),
    });
    if (lat != null && lng != null) {
      qs.set("lat", String(lat));
      qs.set("lng", String(lng));
    }

    navigate(`/map?${qs.toString()}`);
  };

  return (
    <div className="relative min-h-screen overflow-x-hidden text-white">
      <div
        className="fixed inset-0 z-0 bg-cover bg-center bg-no-repeat"
        style={{
          backgroundImage: `url(${kolkataBg})`,
        }}
      />

      <div className="fixed inset-0 z-10 bg-black/60" />
      <div className="fixed inset-0 z-20 bg-gradient-to-b from-black/40 via-black/20 to-black/75" />

      <header
        className={`fixed left-0 right-0 top-0 z-[100] px-4 py-4 transition-all duration-300 ease-in-out md:px-8 ${
          showHeader || mobileMenu ? "translate-y-0" : "-translate-y-full"
        } ${
          isScrolled
            ? "bg-slate-950/90 shadow-2xl backdrop-blur-md border-b border-white/10"
            : "bg-transparent"
        }`}
      >
        <div className="mx-auto max-w-7xl">
          <div className="flex items-center justify-between px-2 py-3">
            <Link to="/" className="group flex shrink-0 items-center gap-3">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center overflow-hidden rounded-full shadow-lg shadow-lime-300/20 transition duration-300 group-hover:scale-105">
                <img
                  src={logo}
                  alt="Amar Sohor Logo"
                  className="h-full w-full object-cover"
                />
              </div>

              <div className="flex flex-col justify-center">
                <h1 className="m-0 text-xl font-bold leading-none tracking-wide md:text-2xl">
                  Amar <span className="text-lime-300">Sohor</span>
                </h1>
              </div>
            </Link>

            <nav className="hidden items-center gap-8 lg:flex">
              <Link to="/" className="relative text-sm font-medium text-lime-300">
                Home
                <span className="absolute -bottom-2 left-0 right-0 h-0.5 rounded-full bg-lime-300" />
              </Link>

              <a href="#about" className="text-sm text-white/70 transition duration-300 hover:text-white">
                About Us
              </a>
              <a href="#report-issue" className="text-sm text-white/70 transition duration-300 hover:text-white">
                Report an Issue
              </a>
              <a href="#your-recommendations" className="text-sm text-white/70 transition duration-300 hover:text-white">
                Your Recommendations
              </a>
              
              <a href="#how-it-works" className="text-sm text-white/70 transition duration-300 hover:text-white">
                How It Works
              </a>
                
              
            </nav>

            {isAuthenticated ? (
              <div className="hidden items-center gap-3 md:flex">
                <Link
                  to={getDashboardPath()}
                  className="flex items-center gap-2 rounded-xl bg-lime-300 px-4 py-2 text-sm font-bold text-black transition duration-300 hover:bg-lime-200"
                >
                  <LayoutDashboard size={16} />
                  <span>{user?.full_name?.split(" ")[0] || "Citizen"}</span>
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="flex items-center gap-1.5 rounded-xl border border-white/20 px-3 py-2 text-xs font-medium text-white/70 transition duration-300 hover:bg-white/10 hover:text-white"
                  title="Sign Out"
                >
                  <LogOut size={14} />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="hidden items-center gap-3 md:flex">
                <Link
                  to="/login"
                  className="rounded-xl border border-white/25 px-5 py-2.5 text-sm font-medium transition duration-300 hover:bg-white/10"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="rounded-xl bg-lime-300 px-5 py-2.5 text-sm font-bold text-black transition duration-300 hover:bg-lime-200 hover:shadow-lg hover:shadow-lime-300/20"
                >
                  Register
                </Link>
              </div>
            )}

            <button
              type="button"
              onClick={() => setMobileMenu(!mobileMenu)}
              aria-label={mobileMenu ? "Close navigation" : "Open navigation"}
              aria-expanded={mobileMenu}
              aria-controls="mobile-navigation"
              className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/10 lg:hidden"
            >
              {mobileMenu ? <X size={21} /> : <Menu size={21} />}
            </button>
          </div>

          {mobileMenu && (
            <div id="mobile-navigation" className="mt-2 rounded-2xl border border-white/15 bg-black/85 p-4 shadow-2xl backdrop-blur-xl lg:hidden">
              <div className="flex flex-col gap-1">
                <Link to="/" onClick={() => setMobileMenu(false)} className="rounded-xl px-4 py-3 text-lime-300 hover:bg-white/10">
                  Home
                </Link>

                <a href="#about" onClick={() => setMobileMenu(false)} className="rounded-xl px-4 py-3 text-white/70 hover:bg-white/10">
                  About Us
                </a>

                <a href="#how-it-works" onClick={() => setMobileMenu(false)} className="rounded-xl px-4 py-3 text-white/70 hover:bg-white/10">
                  How It Works
                </a>

                <a href="#report-issue" onClick={() => setMobileMenu(false)} className="rounded-xl px-4 py-3 text-white/70 hover:bg-white/10">
                  Report an Issue
                </a>

                <a href="#your-recommendations" onClick={() => setMobileMenu(false)} className="rounded-xl px-4 py-3 text-white/70 hover:bg-white/10">
                  Your Recommendations
                </a>
              </div>

              {isAuthenticated ? (
                <div className="mt-3 flex flex-col gap-2">
                  <Link
                    to={getDashboardPath()}
                    onClick={() => setMobileMenu(false)}
                    className="flex items-center justify-center gap-2 rounded-xl bg-lime-300 py-3 text-center text-sm font-bold text-black"
                  >
                    <LayoutDashboard size={16} />
                    <span>{user?.full_name?.split(" ")[0] || "Citizen"}</span>
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenu(false);
                      logout();
                    }}
                    className="flex items-center justify-center gap-2 rounded-xl border border-white/20 py-2.5 text-center text-sm text-white/75 hover:bg-white/10"
                  >
                    <LogOut size={15} />
                    <span>Logout</span>
                  </button>
                </div>
              ) : (
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <Link to="/login" onClick={() => setMobileMenu(false)} className="rounded-xl border border-white/20 py-3 text-center text-sm">
                    Login
                  </Link>
                  <Link to="/register" onClick={() => setMobileMenu(false)} className="rounded-xl bg-lime-300 py-3 text-center text-sm font-bold text-black">
                    Register
                  </Link>
                </div>
              )}
            </div>
          )}
        </div>
      </header>

      <main className="relative z-30">
        <section className="flex min-h-screen items-center px-5 pb-10 pt-32 md:px-10 md:pb-12">
          <div className="mx-auto w-full max-w-7xl">
            <div className="mx-auto max-w-4xl text-center">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-lime-300/20 bg-lime-300/10 px-4 py-2 backdrop-blur-md">
                <span className="h-2 w-2 animate-pulse rounded-full bg-lime-300" />
                <span className="text-xs font-medium tracking-[2px] text-lime-200">
                  SMART CITY • SMARTER LIVING
                </span>
              </div>

              <h2 className="font-serif text-4xl font-bold leading-tight sm:text-5xl md:text-6xl">
                Everything You Need,
                <br />
                <span className="text-lime-300">Around Your City.</span>
              </h2>

              <p className="mx-auto mt-5 max-w-2xl text-sm leading-7 text-white/65 md:text-base">
                Find essential public facilities around you and make your everyday city experience easier, cleaner and smarter.
              </p>

              <div className="relative z-[300] mx-auto mt-10 max-w-4xl">
                <div className="rounded-3xl border border-white/20 bg-white/10 p-2 shadow-2xl shadow-black/30 backdrop-blur-2xl">
                  <div className="flex flex-col lg:flex-row">
                    <div ref={locationBoxRef} className="relative flex min-h-[64px] flex-1 items-center gap-3 px-4">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-lime-300/15 text-lime-300">
                        <MapPin size={21} />
                      </div>

                      <div className="min-w-0 flex-1 text-left">
                        <p className="mb-1 text-[10px] font-medium uppercase tracking-wider text-white/40">
                          Your Location
                        </p>

                        <input
                          type="text"
                          value={location}
                          onFocus={() => setShowSuggestions(true)}
                          onChange={(e) => {
                            setLocation(e.target.value);
                            setSelectedCoords(null);
                            setShowSuggestions(true);
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Escape") setShowSuggestions(false);
                            if (e.key === "Enter") handleFindNearby();
                          }}
                          placeholder="Enter your current location"
                          className="w-full bg-transparent text-sm text-white outline-none placeholder:text-white/40 md:text-base"
                        />
                      </div>

                      {location && (
                        <button
                          type="button"
                          onClick={() => {
                            setLocation("");
                            setSelectedCoords(null);
                          }}
                          className="text-xs text-white/40 hover:text-white"
                          title="Clear location"
                        >
                          ✕
                        </button>
                      )}

                      {/* AUTOCOMPLETE SUGGESTIONS DROPDOWN */}
                      {showSuggestions && (
                        <div className="absolute left-0 right-0 top-[calc(100%+12px)] z-[500] max-h-72 overflow-y-auto rounded-2xl border border-white/15 bg-slate-950/95 p-2 text-left shadow-2xl backdrop-blur-2xl">
                          {isLoadingSuggestions && suggestions.length === 0 ? (
                            <div className="p-3 text-center text-xs text-white/40">
                              Finding locations...
                            </div>
                          ) : suggestions.length > 0 ? (
                            suggestions.map((item, idx) => (
                              <button
                                key={item.label + idx}
                                type="button"
                                onClick={() => handleSelectSuggestion(item)}
                                className="flex w-full items-center gap-3 rounded-xl p-2.5 transition hover:bg-white/10"
                              >
                                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-lime-300/15 text-lime-300">
                                  <MapPin size={18} />
                                </div>
                                <div className="min-w-0 flex-1">
                                  <p className="truncate text-sm font-semibold text-white">
                                    {item.label}
                                  </p>
                                  <p className="truncate text-xs text-white/45">
                                    {item.address}
                                  </p>
                                </div>
                                <span className="shrink-0 text-xs font-medium text-lime-300/80">
                                  Select
                                </span>
                              </button>
                            ))
                          ) : (
                            <div className="p-3 text-center text-xs text-white/40">
                              No locations found matching &quot;{location}&quot;
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="mx-4 h-px bg-white/10 lg:my-3 lg:h-auto lg:w-px" />

                    <div className="relative z-[400] min-w-0 lg:w-[290px]">
                      <button
                        type="button"
                        onClick={() => setShowFacilityMenu(!showFacilityMenu)}
                        className="flex min-h-[64px] w-full items-center gap-3 px-4 text-left"
                      >
                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-lime-300/15 text-lime-300">
                          <Search size={20} />
                        </div>

                        <div className="min-w-0 flex-1">
                          <p className="mb-1 text-[10px] font-medium uppercase tracking-wider text-white/40">
                            Facility
                          </p>

                          <p className="truncate text-sm md:text-base">
                            {selectedFacility || "Select Facility"}
                          </p>
                        </div>

                        <ChevronDown
                          size={19}
                          className={`shrink-0 text-white/60 transition duration-300 ${
                            showFacilityMenu ? "rotate-180" : ""
                          }`}
                        />
                      </button>

                      {showFacilityMenu && (
                        <div className="absolute left-0 right-0 top-[calc(100%+12px)] z-[200] origin-top animate-[fadeIn_.2s_ease-out] rounded-2xl border border-white/15 bg-slate-950/95 p-2 text-left shadow-2xl backdrop-blur-2xl">
                          {facilities.map((facility) => {
                            const Icon = facility.icon;
                            const isSelected = selectedFacility === facility.name;

                            return (
                              <button
                                key={facility.name}
                                type="button"
                                onClick={() => handleFacilitySelect(facility)}
                                className={`flex w-full items-center gap-3 rounded-xl p-3 transition duration-200 ${
                                  isSelected ? "bg-lime-300/15" : "hover:bg-white/10"
                                }`}
                              >
                                <div
                                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
                                    isSelected ? "bg-lime-300 text-black" : "bg-white/10 text-lime-300"
                                  }`}
                                >
                                  <Icon size={20} />
                                </div>

                                <div className="flex-1">
                                  <p className="text-sm font-medium">{facility.name}</p>
                                  <p className="mt-0.5 text-[11px] text-white/40">Find nearby</p>
                                </div>
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </div>

                    <button
                      type="button"
                      onClick={handleFindNearby}
                      className="m-1 flex min-h-[58px] items-center justify-center gap-2 rounded-2xl bg-lime-300 px-7 font-bold text-black shadow-lg shadow-lime-300/10 transition duration-300 hover:scale-[1.02] hover:bg-lime-200"
                    >
                      <Search size={19} />
                      <span>Find Nearby</span>
                    </button>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleCurrentLocation}
                  className="mx-auto mt-4 flex items-center gap-2 text-xs text-white/55 transition hover:text-lime-300"
                >
                  <Navigation size={15} />
                  Use my current location
                </button>
              </div>
            </div>

            <div className="mx-auto mt-6 grid max-w-5xl grid-cols-2 gap-6 md:grid-cols-4">
              {facilities.map((facility) => {
                const Icon = facility.icon;
                const category = getCategoryQuery(facility.name);

                return (
                  <Link
                    key={facility.name}
                    to={category ? `/map?category=${category}` : "/map"}
                    className="group flex min-w-0 flex-col items-center justify-center rounded-3xl border border-white/10 bg-black/25 p-4 text-center backdrop-blur-xl transition duration-300 hover:-translate-y-2 hover:border-lime-300/30 hover:bg-white/10 sm:aspect-square sm:p-6"
                  >
                    <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-lime-300/10 text-lime-300 transition duration-300 group-hover:bg-lime-300 group-hover:text-black sm:h-28 sm:w-28 lg:h-32 lg:w-32">
                      <Icon className="h-10 w-10 sm:h-16 sm:w-16" strokeWidth={1.5} />
                    </div>

                    <p className="mt-6 text-base font-semibold text-white md:text-lg">
                      {facility.name.replace("Nearest ", "")}
                    </p>

                    <p className="mt-1 text-xs text-white/40">
                      Find nearby
                    </p>
                  </Link>
                );
              })}
            </div>

            <div id="report-issue" className="mx-auto mt-6 max-w-5xl scroll-mt-28">
              <div className="relative overflow-hidden rounded-3xl border border-white/15 bg-black/40 p-7 shadow-2xl backdrop-blur-2xl transition duration-300 hover:border-lime-300/40 md:p-9">
                <div className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-lime-300/15 blur-3xl" />
                <div className="pointer-events-none absolute -bottom-20 -left-10 h-44 w-44 rounded-full bg-blue-500/10 blur-2xl" />

                <div className="relative z-10 flex flex-col justify-between gap-6 md:flex-row md:items-center">
                  <div className="max-w-2xl">
                    <div className="inline-flex items-center gap-2 rounded-full border border-lime-300/25 bg-lime-300/10 px-3.5 py-1 text-xs font-bold uppercase tracking-[2px] text-lime-300">
                      <MapPin size={13} />
                      <span>Citizen Issue Report</span>
                    </div>

                    <h3 className="mt-3 font-serif text-2xl font-bold text-white md:text-3xl">
                      Report an issue with a public facility.
                    </h3>

                    <p className="mt-2.5 text-sm leading-relaxed text-white/65 md:text-base">
                      Find the facility on the map and let the right agency know about any problem that needs attention.
                    </p>
                    {/* Facility type tags */}
                    <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-white/70">
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Trash2 size={13} className="text-lime-300" /> Dustbins
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Droplets size={13} className="text-lime-300" /> Water Dispensers
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <DoorOpen size={13} className="text-lime-300" /> Public Toilets
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Car size={13} className="text-lime-300" /> Parking Spots
                      </span>
                    </div>
                  </div>

                  <div className="shrink-0">
                    <Link
                      to="/map"
                      className="group inline-flex w-full items-center justify-center gap-2.5 rounded-2xl bg-lime-300 px-7 py-4 text-sm font-bold text-black shadow-lg shadow-lime-300/15 transition duration-300 hover:scale-[1.02] hover:bg-lime-200 md:w-auto md:text-base"
                    >
                      <span>Report an Issue</span>
                      <ArrowRight size={18} className="transition-transform duration-300 group-hover:translate-x-1" />
                    </Link>
                  </div>
                </div>
              </div>
            </div>

            {/* CITIZEN FACILITY RECOMMENDATION CARD */}
            <div id="your-recommendations" className="mx-auto mt-6 max-w-5xl scroll-mt-28">
              <div className="relative overflow-hidden rounded-3xl border border-white/15 bg-black/40 p-7 shadow-2xl backdrop-blur-2xl transition duration-300 hover:border-lime-300/40 md:p-9">
                {/* Decorative background gradients */}
                <div className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-lime-300/15 blur-3xl" />
                <div className="pointer-events-none absolute -bottom-20 -left-10 h-44 w-44 rounded-full bg-blue-500/10 blur-2xl" />

                <div className="relative z-10 flex flex-col justify-between gap-6 md:flex-row md:items-center">
                  <div className="max-w-2xl">
                    <div className="inline-flex items-center gap-2 rounded-full border border-lime-300/25 bg-lime-300/10 px-3.5 py-1 text-xs font-bold tracking-[2px] text-lime-300 uppercase">
                      <Sparkles size={13} />
                      <span>Citizen Recommendation</span>
                    </div>

                    <h3 className="mt-3 font-serif text-2xl font-bold text-white md:text-3xl">
                      Notice a missing facility in your neighborhood?
                    </h3>

                    <p className="mt-2.5 text-sm leading-relaxed text-white/65 md:text-base">
                      Recommend new spots for <strong className="text-lime-300 font-semibold">dustbins</strong>, <strong className="text-lime-300 font-semibold">water dispensers</strong>, <strong className="text-lime-300 font-semibold">public toilets</strong>, or <strong className="text-lime-300 font-semibold">parking spaces</strong>. Provide your location and upload a photo to notify government authorities.
                    </p>

                    {/* Facility type tags */}
                    <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-white/70">
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Trash2 size={13} className="text-lime-300" /> Dustbins
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Droplets size={13} className="text-lime-300" /> Water Dispensers
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <DoorOpen size={13} className="text-lime-300" /> Public Toilets
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-1.5">
                        <Car size={13} className="text-lime-300" /> Parking Spots
                      </span>
                    </div>
                  </div>

                  <div className="shrink-0">
                    <Link
                      to="/citizen/recommendation"
                      className="group inline-flex w-full items-center justify-center gap-2.5 rounded-2xl bg-lime-300 px-7 py-4 text-sm font-bold text-black shadow-lg shadow-lime-300/15 transition duration-300 hover:scale-[1.02] hover:bg-lime-200 md:w-auto md:text-base"
                    >
                      <span>Recommend a Facility</span>
                      <ArrowRight size={18} className="transition-transform duration-300 group-hover:translate-x-1" />
                    </Link>
                  </div>
                </div>
              </div>
            </div>
{/* HOMEPAGE STATISTICS */}
<section className="mx-auto mt-8 max-w-5xl px-1">
  <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
    {[
      { label: "Total Facilities", value: stats.data?.total_facilities, icon: Building2 },
      { label: "Total Categories", value: stats.data?.total_categories, icon: Layers },
      { label: "Registered Citizens", value: stats.data?.registered_users, icon: Users },
      { label: "Agency Members", value: stats.data?.total_agency_members, icon: Landmark },
    ].map((item) => {
      const Icon = item.icon;
      return (
        <div
          key={item.label}
          className="group relative overflow-hidden rounded-2xl border border-lime-300/15 bg-black/40 p-5 text-center shadow-xl backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:border-lime-300/50 hover:bg-lime-300/[0.06] md:p-6"
        >
          <div className="relative mx-auto flex h-11 w-11 items-center justify-center rounded-xl border border-lime-300/20 bg-lime-300/10 text-lime-300">
            <Icon size={21} />
          </div>
          <h3 className="relative mt-4 text-3xl font-bold text-lime-300 md:text-4xl">
            <AnimatedCounter value={item.value} />
          </h3>
          <p className="relative mt-2 text-xs font-medium tracking-wide text-white/60 md:text-sm">
            {item.label}
          </p>
        </div>
      );
    })}
  </div>
</section>
            {/* RETROFITTED ABOUT SECTION WITH SLIDESHOW */}
        <section id="about" className="mx-auto mt-6 max-w-5xl scroll-mt-28">
          <div className="overflow-hidden rounded-3xl border border-white/15 bg-black/40 shadow-2xl backdrop-blur-2xl md:grid md:grid-cols-[1.1fr_0.9fr]">
            {/* Left Column: Compact Content */}
            <div className="p-7 md:p-9">
              <p className="text-[11px] font-bold tracking-[3px] text-lime-300">
                ABOUT AMAR SOHOR
              </p>

              <h2 className="mt-2 font-serif text-2xl font-bold leading-tight text-white md:text-3xl">
                A smarter way to connect citizens with their city.
              </h2>

              <div className="mt-4 space-y-3 text-xs leading-6 text-white/70 md:text-sm">
                <p>
                  Amar Sohor is a citizen-centric platform making essential public facilities easier to find, access, and maintain.
                </p>
                <p>
                  Easily locate dustbins, public toilets, drinking water points, or parking spaces. Citizens can report facility issues directly to government agencies with supporting evidence for rapid resolution.
                </p>
                <p className="font-medium text-lime-200">
                  Find it. Report it. Improve your city.
                </p>
              </div>
            </div>

            {/* Right Column: Dynamic Slideshow */}
            <div className="relative min-h-[220px] border-t border-white/10 bg-black/20 md:border-l md:border-t-0">
              {ABOUT_SLIDES.map((slide, index) => (
                <div
                  key={slide.url}
                  className={`absolute inset-0 transition-opacity duration-1000 ease-in-out ${
                    index === currentSlide ? "opacity-100" : "opacity-0 pointer-events-none"
                  }`}
                >
                  <div
                    className="absolute inset-0 bg-cover bg-center"
                    style={{
                      backgroundImage: `linear-gradient(180deg, rgba(0,0,0,0.2), rgba(0,0,0,0.6)), url('${slide.url}')`,
                    }}
                  />
                  <div className="absolute inset-0 bg-gradient-to-br from-lime-300/10 via-transparent to-black/60" />
                </div>
              ))}

              <div className="relative flex h-full flex-col justify-between p-5 md:p-6">
                <div className="flex gap-1.5 self-end">
                  {ABOUT_SLIDES.map((_, index) => (
                    <button
                      key={index}
                      type="button"
                      onClick={() => setCurrentSlide(index)}
                      className={`h-1.5 rounded-full transition-all duration-300 ${
                        index === currentSlide ? "w-6 bg-lime-300" : "w-1.5 bg-white/40"
                      }`}
                      aria-label={`Go to slide ${index + 1}`}
                    />
                  ))}
                </div>

                <div className="rounded-xl border border-white/15 bg-black/40 p-3.5 backdrop-blur-md">
                  <p className="text-[10px] font-bold uppercase tracking-[2px] text-lime-300">
                    {ABOUT_SLIDES[currentSlide].label}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="mx-auto max-w-7xl scroll-mt-28 px-5 py-6 md:px-10">
          <div className="mb-6">
            <p className="text-xs font-bold tracking-[4px] text-lime-300">
              HOW IT WORKS
            </p>

            <h2 className="mt-3 font-serif text-3xl font-bold md:text-5xl">
              Find what you need.
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            <div className="rounded-3xl border border-white/10 bg-black/30 p-7 backdrop-blur-xl">
              <span className="text-sm font-bold text-lime-300">01</span>
              <h3 className="mt-4 text-xl font-bold">Select Facility</h3>
              <p className="mt-2 text-sm leading-6 text-white/45">
                Choose your suitable facilities like dustbin, toilet, parking area or drinking water point.
              </p>
            </div>

            <div className="rounded-3xl border border-white/10 bg-black/30 p-7 backdrop-blur-xl">
              <span className="text-sm font-bold text-lime-300">02</span>
              <h3 className="mt-4 text-xl font-bold">Enter Location</h3>
              <p className="mt-2 text-sm leading-6 text-white/45">
                Enter your current location manually or use your device location.
              </p>
            </div>

            <div className="rounded-3xl border border-white/10 bg-black/30 p-7 backdrop-blur-xl">
              <span className="text-sm font-bold text-lime-300">03</span>
              <h3 className="mt-4 text-xl font-bold">Find Nearby</h3>
              <p className="mt-2 text-sm leading-6 text-white/45">
                Get the closest useful facility around your selected location.
              </p>
            </div>
          </div>
        </section>

          </div>
        </section>

        
      </main>

      <footer className="relative z-30 overflow-hidden border-t border-white/15 bg-white/[0.08] px-5 py-4 text-white shadow-[0_-10px_40px_rgba(0,0,0,0.15)] backdrop-blur-2xl md:px-10">
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -left-40 -top-32 h-80 w-80 rounded-full bg-lime-300/10 blur-[120px]" />
          <div className="absolute -bottom-40 -right-32 h-96 w-96 rounded-full bg-blue-400/10 blur-[130px]" />
          <div className="absolute inset-0 bg-gradient-to-br from-white/[0.04] via-transparent to-lime-300/[0.02]" />

        </div>

        <div className="relative mx-auto max-w-7xl">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="md:col-span-1">
              <Link to="/" className="group inline-flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center overflow-hidden rounded-full border border-lime-300/30 bg-white/[0.08] shadow-lg shadow-lime-300/10 backdrop-blur-md transition duration-300 group-hover:scale-105">
                  <img
                    src={logo}
                    alt="Amar Sohor Logo"
                    className="h-full w-full object-cover"
                  />
                </div>

                <div>
                  <h3 className="text-xl font-bold tracking-wide text-white">
                    Amar <span className="text-lime-300">Sohor</span>
                  </h3>
                  <p className="mt-1 text-[11px] tracking-wide text-white/40">
                    My City. My Responsibility.
                  </p>
                </div>
              </Link>

              <p className="mt-3 max-w-sm text-sm leading-6 text-white/50">
                A citizen-centric smart city platform designed to help people discover public facilities and stay connected with their city.
              </p>

              <div className="mt-3 flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-lime-300" />
                <span className="h-px w-12 bg-lime-300/40" />
                <span className="text-[10px] font-semibold uppercase tracking-[2px] text-lime-300/70">
                  Smart City Platform
                </span>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-bold uppercase tracking-[3px] text-lime-300">
                Contact Us
              </h4>

              <div className="mt-4 flex flex-col gap-4">
                <a href="mailto:amarsohor@gmail.com" className="group flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-lime-300 backdrop-blur-md transition duration-300 group-hover:border-lime-300/30 group-hover:bg-lime-300 group-hover:text-[#081b2e]">
                    <Mail size={17} />
                  </div>
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-white/30">Email</p>
                    <p className="mt-1 text-sm text-white/70 transition group-hover:text-lime-300">
                      amarsohor@gmail.com
                    </p>
                  </div>
                </a>

                <a href="tel:+919876543210" className="group flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-lime-300 backdrop-blur-md transition duration-300 group-hover:border-lime-300/30 group-hover:bg-lime-300 group-hover:text-[#081b2e]">
                    <Phone size={17} />
                  </div>
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-white/30">Phone</p>
                    <p className="mt-1 text-sm text-white/70 transition group-hover:text-lime-300">
                      +91 98765 43210
                    </p>
                  </div>
                </a>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-bold uppercase tracking-[3px] text-lime-300">
                Follow Us
              </h4>

              <p className="mt-4 max-w-xs text-sm leading-6 text-white/45">
                Stay connected with Amar Sohor and follow our latest updates across social platforms.
              </p>

              <div className="mt-4 flex flex-wrap gap-3">
                <a
                  href="https://facebook.com"
                  target="_blank"
                  rel="noreferrer"
                  aria-label="Facebook"
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-white/65 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-lime-300/40 hover:bg-lime-300 hover:text-[#081b2e] hover:shadow-lg hover:shadow-lime-300/10"
                >
                  <span className="text-lg font-bold">f</span>
                </a>

                <a
                  href="https://instagram.com"
                  target="_blank"
                  rel="noreferrer"
                  aria-label="Instagram"
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-white/65 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-lime-300/40 hover:bg-lime-300 hover:text-[#081b2e] hover:shadow-lg hover:shadow-lime-300/10"
                >
                  <span className="text-lg font-bold">◎</span>
                </a>

                <a
                  href="https://youtube.com"
                  target="_blank"
                  rel="noreferrer"
                  aria-label="YouTube"
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-white/65 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-lime-300/40 hover:bg-lime-300 hover:text-[#081b2e] hover:shadow-lg hover:shadow-lime-300/10"
                >
                  <span className="text-xs font-bold">▶</span>
                </a>

                <a
                  href="https://x.com"
                  target="_blank"
                  rel="noreferrer"
                  aria-label="X / Twitter"
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/[0.07] text-white/65 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-lime-300/40 hover:bg-lime-300 hover:text-[#081b2e] hover:shadow-lg hover:shadow-lime-300/10"
                >
                  <span className="text-sm font-bold">𝕏</span>
                </a>
              </div>
            </div>
          </div>

          <div className="my-5 h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

          <div className="flex flex-col items-center justify-between gap-3 text-center md:flex-row md:text-left">
            <p className="text-xs text-white/35">
              © 2026 Amar Sohor. All rights reserved.
            </p>

            <p className="text-xs text-white/35">
              Making cities smarter, cleaner and more connected.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default HomePage;
