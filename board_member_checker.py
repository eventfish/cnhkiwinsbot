import gspread
from oauth2client.service_account import ServiceAccountCredentials
#sheet settings
SHEET_NAME = "CNH KIWIN'S Discord Bot Integration" #the name of gsheet
boardColumns = {
    "President": 0,        #column index 0 (A)
    "Vice President": 1,   #column index 1 (B)
    "Treasurer": 2,        #column index 2 (C)
    "Secretary": 3,        #column index 3 (D)
    "DLT": 4,              #column index 4 (E)
    "Board Member": 5,     #column index 5 (F)
    "Dues-Paid Member": 6, #column index 6 (G)
    "Bulletin Editor": 7,  #column index 7 (H)
}

def _get_sheet():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name("[hidden]", scope)
    client = gspread.authorize(creds)
    return client.open(SHEET_NAME).sheet1

def is_dues_paid_member(full_name: str) -> bool:
    try: 
        sheet = _get_sheet()
        dues_paid_col_index = boardColumns["Dues-Paid Member"] + 1
        column_values = sheet.col_values(dues_paid_col_index)

        #check if the cleaned name exists in the new column values
        cleaned_full_name = full_name.strip().lower()
        for name in column_values:
            if name.strip().lower() == cleaned_full_name:
                return True
        return False
    except Exception as e:
        print(f"Google Sheets Error (is_dues_paid_member): {e}")
        return False

def is_board_member(full_name: str) -> list[str]:
    try:
        sheet = _get_sheet()
        roles = []
        cleaned_full_name = full_name.strip().lower()

        for role, col_index in boardColumns.items():
            if role == "Dues-Paid Member":
                continue

            column_values = sheet.col_values(col_index + 1)
            if any(name.strip().lower() == cleaned_full_name for name in column_values):
                roles.append(role)

        return roles
    except Exception as e:
        print(f"Google Sheets Error: {e}")
        return []