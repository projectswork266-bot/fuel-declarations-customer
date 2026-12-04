
import streamlit as st
import pymupdf
from supabase import create_client
from pathlib import PurePosixPath

class CloudPath:
    def __init__(self, path): self.path = str(path).strip('/')
    @property
    def name(self): return PurePosixPath(self.path).name
    @property
    def stem(self): return PurePosixPath(self.path).stem
    @property
    def parent(self): return CloudPath(str(PurePosixPath(self.path).parent))
    def __truediv__(self, other): return CloudPath(self.path + '/' + str(other))
    def __str__(self): return self.path
    def __eq__(self, other): return isinstance(other, CloudPath) and self.path == other.path
    def with_name(self, name): return self.parent / name
    def glob(self, pattern):
        offset = 0
        while True:
            rows = bucket().list(self.path, {'limit': 100, 'offset': offset, 'sortBy': {'column': 'name', 'order': 'asc'}})
            for row in rows:
                if row.get('id') and row['name'].endswith('.pdf'): yield self / row['name']
            if len(rows) < 100: break
            offset += len(rows)
    def read_bytes(self): return bucket().download(self.path)
    def exists(self): return any(p == self for p in self.parent.glob('*.pdf'))
    def replace(self, target): bucket().move(self.path, target.path)
    def unlink(self): bucket().remove([self.path])

def bucket(): return client.storage.from_('declarations')

from datetime import date

CURRENT_DIR = CloudPath("Current")

PUBLIC_DECLARATIONS_LIMIT = 3

STATIONS = {'9001': {'BG': 'Тестова станция 1', 'EN': 'Demo Station 1'}, '9002': {'BG': 'Тестова станция 2', 'EN': 'Demo Station 2'}, '9003': {'BG': 'Тестова станция 3', 'EN': 'Demo Station 3'}}

FUELS = [
    "Super 95",
    "MaxxMotion95",
    "MaxxMotion100",
    "Diesel",
    "MaxxMotion Diesel",
    "AdBlue"
]

TEXT = {
    "BG": {
        "title": "Декларации за съответствие на горивата",
        "station": "Обект",
        "instruction": "Изберете вид гориво",
        "date": "Дата на доставка",
        "view": "Преглед",
        "close": "Затвори",
        "empty": "Няма публикувани декларации.",
        "invalid": "Невалиден или липсващ номер на обект.",
        "error": "Документът не може да бъде визуализиран.",
        "refresh": "Документът се обновява. Презаредете страницата.",
        "footer": "За допълнителна информация се обърнете към персонала на станцията."
    },
    "EN": {
        "title": "Fuel declarations of conformity",
        "station": "Station",
        "instruction": "Select fuel type",
        "date": "Delivery date",
        "view": "View declaration",
        "close": "Close",
        "empty": "No declarations available.",
        "invalid": "Invalid or missing station number.",
        "error": "The document cannot be displayed.",
        "refresh": "The document is being updated. Please refresh the page.",
        "footer": "For further information, please contact the station staff."
    }
}

st.set_page_config(
    page_title="Fuel Declarations",
    page_icon="⛽",
    layout="centered"
)

client = create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_KEY'])

# VISUAL DESIGN

st.markdown("""
<style>

    .stApp {
        background-color: #FFFFFF;
        color: #173B5E;
    }

    .block-container {
        max-width: 700px;
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    header[data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stToolbar"] {
        display: none;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    h1, h2, h3 {
        color: #003C71 !important;
    }

    .page-heading {
        font-size: 26px;
        font-weight: 700;
        color: #003C71;
        line-height: 1.3;
        margin-bottom: 12px;
    }

    .station-label {
        font-size: 14px;
        color: #64748B;
        margin-bottom: 8px;
    }

    .green-line {
        height: 4px;
        background-color: #65B32E;
        border-radius: 4px;
        margin-bottom: 20px;
    }

    [data-testid="stExpander"] {
        background-color: white;
        border: 1px solid #DCE5ED;
        border-radius: 12px;
        margin-bottom: 8px;
    }

    [data-testid="stExpander"] summary {
        padding: 14px;
        font-weight: 600;
        color: #003C71;
    }

    [data-testid="stExpander"] summary p {
        color: #003C71;
        font-size: 16px;
    }

    .stButton > button {
        background-color: #00539B;
        color: white;
        border: none;
        border-radius: 8px;
        min-height: 44px;
        font-weight: 600;
    }

    .stButton > button:hover {
        background-color: #003C71;
        color: white;
    }

    .delivery-date {
        color: #173B5E;
        font-size: 15px;
        font-weight: 600;
        margin-top: 8px;
        margin-bottom: 8px;
    }

    .page-footer {
        color: #64748B;
        font-size: 12px;
        text-align: center;
        margin-top: 24px;
        padding: 16px;
        border-top: 1px solid #DCE5ED;
    }

    @media (max-width: 600px) {

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 1rem;
        }

        .page-heading {
            font-size: 23px;
        }
    }

</style>
""", unsafe_allow_html=True)

# LANGUAGE

language = st.radio(
    "Language",
    ["BG", "EN"],
    horizontal=True,
    label_visibility="collapsed"
)

t = TEXT[language]

# STATION

station = st.query_params.get("station", "")

if station not in STATIONS:
    st.error(t["invalid"])
    st.stop()

station_name = STATIONS[station][language]

st.markdown(
    '<div class="green-line"></div>',
    unsafe_allow_html=True
)

st.markdown(
    f'<div class="station-label">'
    f'{t["station"]} {station} | {station_name}'
    f'</div>',
    unsafe_allow_html=True
)

st.markdown(
    f'<div class="page-heading">'
    f'{t["title"]}</div>',
    unsafe_allow_html=True
)

st.write(t["instruction"])

if "selected_pdf" not in st.session_state:
    st.session_state.selected_pdf = None

# DECLARATIONS

for fuel in FUELS:

    fuel_name = fuel.replace(" ", "_")

    fuel_folder = (
        CURRENT_DIR / f"DEMO {station}" / fuel_name
    )

    declarations = []

    try:
        cloud_files = list(fuel_folder.glob("*.pdf"))
    except Exception:
        st.error(t["error"])
        cloud_files = []
    for file in cloud_files:

        if not file.name.startswith(fuel_name + "_"):
            continue

        try:

            date_text = file.name[
                len(fuel_name) + 1:
                len(fuel_name) + 11
            ]

            delivery_date = date.fromisoformat(
                date_text
            )

            declarations.append(
                (delivery_date, file)
            )

        except ValueError:
            continue

    declarations.sort(
        key=lambda item: (
            item[0],
            item[1].name
        ),
        reverse=True
    )

    declarations = declarations[
        :PUBLIC_DECLARATIONS_LIMIT
    ]

    with st.expander(f"⛽  {fuel}"):

        if not declarations:
            st.info(t["empty"])

        for delivery_date, file in declarations:

            document_id = (
                f"{station}_{fuel_name}_{file.name}"
            )

            formatted_date = delivery_date.strftime(
                "%d.%m.%Y"
            )

            st.markdown(
                f'<div class="delivery-date">'
                f'{t["date"]}: {formatted_date}'
                f'</div>',
                unsafe_allow_html=True
            )

            is_open = (
                st.session_state.selected_pdf
                == document_id
            )

            button_label = (
                t["close"] if is_open
                else t["view"]
            )

            if st.button(
                button_label,
                key=f"view_{document_id}",
                use_container_width=True
            ):

                if is_open:
                    st.session_state.selected_pdf = None
                else:
                    st.session_state.selected_pdf = (
                        document_id
                    )

                st.rerun()

            if (
                st.session_state.selected_pdf
                == document_id
            ):

                try:

                    pdf_data = file.read_bytes()

                    with pymupdf.open(
                        stream=pdf_data,
                        filetype="pdf"
                    ) as document:

                        for page in document:

                            pix = page.get_pixmap(
                                matrix=pymupdf.Matrix(2, 2)
                            )

                            st.image(
                                pix.tobytes("png"),
                                use_container_width=True
                            )

                except OSError:
                    st.warning(t["refresh"])

                except Exception:
                    st.error(t["error"])

            st.divider()

st.markdown(
    f'<div class="page-footer">'
    f'{t["footer"]}</div>',
    unsafe_allow_html=True
)
