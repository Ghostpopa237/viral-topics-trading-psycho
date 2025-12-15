import streamlit as st
import requests
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import re

# YouTube API Key - USE ENVIRONMENT VARIABLES IN PRODUCTION!
API_KEY = st.secrets.get("AIzaSyBd08L8CArD0ZVb1T7CtLn_1a7nYORsW8s")
YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEO_URL = "https://www.googleapis.com/youtube/v3/videos"
YOUTUBE_CHANNEL_URL = "https://www.googleapis.com/youtube/v3/channels"

# Fixed language as English
LANGUAGE_CODE = "en"

def parse_duration(duration):
    """
    Parse ISO 8601 duration format to total seconds.
    Example: 'PT1H30M15S' -> 5415 seconds
    """
    if not duration:
        return 0
    
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
    if not match:
        return 0
    
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    
    return hours * 3600 + minutes * 60 + seconds

def format_duration(seconds):
    """Convert seconds to readable format (HH:MM:SS or MM:SS)"""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"

def parse_published_date(date_string):
    """Parse YouTube's published date format"""
    try:
        return datetime.strptime(date_string, "%Y-%m-%dT%H:%M:%SZ")
    except:
        return None

def get_video_age(published_date):
    """Calculate video age in a readable format"""
    if not published_date:
        return "Unknown"
    
    now = datetime.utcnow()
    diff = now - published_date
    
    days = diff.days
    if days < 1:
        return "Today"
    elif days == 1:
        return "1 day ago"
    elif days < 7:
        return f"{days} days ago"
    elif days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    elif days < 365:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''} ago"
    else:
        years = days // 365
        return f"{years} year{'s' if years > 1 else ''} ago"

# Streamlit App Title
st.title("YouTube Viral Topics Tool")
st.info("🔍 Searching for English videos only")

# Input Fields
col1, col2 = st.columns(2)

with col1:
    days = st.number_input("Days to Search (1-30):", min_value=1, max_value=30, value=5)
    min_video_length = st.number_input("Minimum Video Length (minutes):", min_value=0, max_value=180, value=5)
    max_video_age_months = st.number_input("Maximum Video Age (months):", min_value=1, max_value=24, value=10)

with col2:
    max_subscribers = st.number_input("Maximum Subscribers:", min_value=100, max_value=1000000, value=3000)
    duration_filter = st.selectbox(
        "Video Duration Category:",
        options=["any", "short (< 4 min)", "medium (4-20 min)", "long (> 20 min)"],
        index=0
    )

# Map duration filter to API parameter
duration_map = {
    "any": "any",
    "short (< 4 min)": "short",
    "medium (4-20 min)": "medium",
    "long (> 20 min)": "long"
}

# List of keywords
keywords = [
    "trading psychology", "trading mindset", "trader psychology", 
    "master your mind trading", "mental edge trading", "psychology of trading", 
    "day trading psychology", "forex mindset", "mental toughness trading", 
    "emotional control trading", "trading discipline", "how to control emotions trading", 
    "fear and greed trading", "overcoming fear in trading", "trading anxiety", 
    "trading stress management", "psychology of winning trading", "winning mindset trading", 
    "trader mental health", "trading addiction", "dopamine trading", 
    "impulse control trading", "stop overtrading", "revenge trading psychology", 
    "fomo trading", "trading patience", "mindfulness in trading", 
    "stoic trader", "trading in the zone", "inner game of trading", 
    "trading habits", "consistency in trading", "why traders lose psychology", 
    "psychology of money", "brain wiring trading", "cognitive biases trading", 
    "trading philosophy", "mental resilience trading"
]

# Fetch Data Button
if st.button("Fetch Data"):
    try:
        # Calculate date range
        start_date = (datetime.utcnow() - timedelta(days=int(days))).isoformat("T") + "Z"
        
        # Calculate maximum age cutoff date
        max_age_cutoff = datetime.utcnow() - relativedelta(months=max_video_age_months)
        
        all_results = []
        min_duration_seconds = min_video_length * 60  # Convert minutes to seconds

        # Progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()

        # Iterate over the list of keywords
        for idx, keyword in enumerate(keywords):
            status_text.text(f"Searching for keyword: {keyword} ({idx + 1}/{len(keywords)})")
            progress_bar.progress((idx + 1) / len(keywords))

            # Define search parameters
            search_params = {
                "part": "snippet",
                "q": keyword,
                "type": "video",
                "order": "viewCount",
                "publishedAfter": start_date,
                "maxResults": 10,
                "videoDuration": duration_map[duration_filter],
                "relevanceLanguage": LANGUAGE_CODE,
                "key": API_KEY,
            }

            # Fetch video data
            response = requests.get(YOUTUBE_SEARCH_URL, params=search_params)
            data = response.json()

            # Check for API errors
            if "error" in data:
                st.error(f"API Error: {data['error']['message']}")
                break

            # Check if "items" key exists
            if "items" not in data or not data["items"]:
                continue

            videos = data["items"]
            video_ids = [video["id"]["videoId"] for video in videos if "id" in video and "videoId" in video["id"]]
            channel_ids = [video["snippet"]["channelId"] for video in videos if "snippet" in video and "channelId" in video["snippet"]]

            if not video_ids or not channel_ids:
                continue

            # Fetch video statistics AND content details (for duration)
            stats_params = {
                "part": "statistics,contentDetails,snippet",
                "id": ",".join(video_ids),
                "key": API_KEY
            }
            stats_response = requests.get(YOUTUBE_VIDEO_URL, params=stats_params)
            stats_data = stats_response.json()

            if "items" not in stats_data or not stats_data["items"]:
                continue

            # Fetch channel statistics
            channel_params = {"part": "statistics", "id": ",".join(channel_ids), "key": API_KEY}
            channel_response = requests.get(YOUTUBE_CHANNEL_URL, params=channel_params)
            channel_data = channel_response.json()

            if "items" not in channel_data or not channel_data["items"]:
                continue

            # Create a dictionary for quick channel lookup
            channel_dict = {ch["id"]: ch for ch in channel_data["items"]}

            # Collect results
            for video_detail in stats_data["items"]:
                video_id = video_detail["id"]
                channel_id = video_detail["snippet"]["channelId"]
                
                # Get published date and check age
                published_at_str = video_detail["snippet"].get("publishedAt", "")
                published_date = parse_published_date(published_at_str)
                
                # Skip if video is older than maximum age
                if published_date and published_date < max_age_cutoff:
                    continue
                
                # Get duration and parse it
                duration_iso = video_detail.get("contentDetails", {}).get("duration", "PT0S")
                duration_seconds = parse_duration(duration_iso)
                
                # Check minimum duration
                if duration_seconds < min_duration_seconds:
                    continue
                
                # Check language - must be English
                video_language = video_detail.get("snippet", {}).get("defaultLanguage", "")
                audio_language = video_detail.get("snippet", {}).get("defaultAudioLanguage", "")
                
                # Skip if video has language info and it's not English
                if video_language and not video_language.startswith("en"):
                    if audio_language and not audio_language.startswith("en"):
                        continue
                
                # Get channel info
                channel_info = channel_dict.get(channel_id)
                if not channel_info:
                    continue
                
                subs = int(channel_info["statistics"].get("subscriberCount", 0))
                
                # Check subscriber count
                if subs >= max_subscribers:
                    continue
                
                title = video_detail["snippet"].get("title", "N/A")
                description = video_detail["snippet"].get("description", "")[:200]
                video_url = f"https://www.youtube.com/watch?v={video_id}"
                views = int(video_detail["statistics"].get("viewCount", 0))
                video_age = get_video_age(published_date)
                
                all_results.append({
                    "Title": title,
                    "Description": description,
                    "URL": video_url,
                    "Views": views,
                    "Subscribers": subs,
                    "Duration": format_duration(duration_seconds),
                    "Duration_Seconds": duration_seconds,
                    "Keyword": keyword,
                    "Published": published_date.strftime("%Y-%m-%d") if published_date else "Unknown",
                    "Age": video_age
                })

        # Clear progress indicators
        progress_bar.empty()
        status_text.empty()

        # Remove duplicates based on URL
        seen_urls = set()
        unique_results = []
        for result in all_results:
            if result["URL"] not in seen_urls:
                seen_urls.add(result["URL"])
                unique_results.append(result)

        # Sort by views (highest first)
        unique_results.sort(key=lambda x: x["Views"], reverse=True)

        # Display results
        if unique_results:
            st.success(f"Found {len(unique_results)} unique English videos (less than {max_video_age_months} months old)!")
            
            # Summary stats
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Videos", len(unique_results))
            with col2:
                avg_views = sum(r["Views"] for r in unique_results) // len(unique_results)
                st.metric("Avg Views", f"{avg_views:,}")
            with col3:
                avg_subs = sum(r["Subscribers"] for r in unique_results) // len(unique_results)
                st.metric("Avg Subscribers", f"{avg_subs:,}")
            
            st.write("---")
            
            for result in unique_results:
                st.markdown(
                    f"**Title:** {result['Title']}  \n"
                    f"**Description:** {result['Description']}...  \n"
                    f"**URL:** [Watch Video]({result['URL']})  \n"
                    f"**Views:** {result['Views']:,}  \n"
                    f"**Subscribers:** {result['Subscribers']:,}  \n"
                    f"**Duration:** {result['Duration']}  \n"
                    f"**Published:** {result['Published']} ({result['Age']})  \n"
                    f"**Keyword:** {result['Keyword']}"
                )
                st.write("---")
        else:
            st.warning("No results found matching your criteria. Try adjusting the filters.")

    except Exception as e:
        st.error(f"An error occurred: {e}")
        st.exception(e)
