"""Constants, gazetteers, and the target schema for the Obligation Data Sheet.

Single source of truth for everything tunable. Gazetteers come from
standard drafting conventions (RFC 2119 / ISO directives: shall=mandatory, should=voluntary).
"""

# --- Per-document constants (columns A,B,C,F,P,R) -------------------------------
FRAMEWORK = "GRI"
STANDARD = "GRI-303"
REG_REF = "GRI-303"
SECTOR = "All Sectors"
SOURCE_DATE = "JUNE, 2018"
SOURCE_LINK = "https://www.globalreporting.org/standards/standards-development/"

# --- Target schema: exact headers from gold sheet row 10, columns A..S ----------
COLUMNS = [
    "Reporting Framework",        # A
    "Regulatory Standard",        # B
    "Regulatory Reference",       # C
    "Reference Paragraph",        # D
    "Metric/ Reporting Code",     # E
    "Asset Class or Sector",      # F
    "Reporting Metric - 1",       # G
    "Reporting Metric - 2",       # H
    "Reporting Metric - 3",       # I
    "Reporting Metric - 4",       # J
    "Disclosure Type",            # K
    "Reporting Metric Category",  # L
    "Allowed Values",             # M
    "Unit of Measurement",        # N
    "Guidance",                   # O
    "Source as of Date",          # P
    "Source Page",                # Q
    "Source Link",                # R
    "Sr No",                      # S
]

# --- Deontic gazetteers (column K) ----------------------------------------------
# shall/must -> Mandatory ; should -> Voluntary ; may/can -> permission/optional
ADVISORY_CUES = (
    "should", "recommended", "ought to", "is encouraged to",
    "it is advisable", "best practice", "preferably",
)
# Conditional triggers -> a mandatory-band sub-item gated by these is Conditional Mandatory
CONDITION_CUES = (
    "if applicable", "where applicable", "if relevant", "where relevant",
    "as appropriate", "where necessary", "to the extent that", "if any",
)

# --- Band names ------------------------------------------------------------------
BAND_REQUIREMENTS = "REQUIREMENTS"
BAND_RECOMMENDATIONS = "RECOMMENDATIONS"
BAND_GUIDANCE = "GUIDANCE"
BAND_COMPILATION = "COMPILATION"   # "Compilation requirements" sub-band (still mandatory)
BAND_BACKGROUND = "BACKGROUND"     # contextual, not exported

# Bands that produce obligation rows
OBLIGATION_BANDS = {BAND_REQUIREMENTS, BAND_RECOMMENDATIONS, BAND_COMPILATION}
MANDATORY_BANDS = {BAND_REQUIREMENTS, BAND_COMPILATION}
