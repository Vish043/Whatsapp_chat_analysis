import re
import pandas as pd

def preprocess(data):
    # Try multiple date patterns (DD/MM/YYYY and MM/DD/YYYY formats)
    patterns = [
        '\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}\s[ap]m\s-\s',  # Lowercase am/pm (e.g., "7:31 am -")
        '\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}\s[AP]M\s-\s',  # Uppercase AM/PM
        '\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}\s-\s',  # Standard format without AM/PM
        '\[\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}:\d{2}\s[ap]m\]',  # Brackets with lowercase am/pm
        '\[\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}:\d{2}\s[AP]M\]',  # Brackets with uppercase AM/PM
        '\[\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}:\d{2}\]',  # Brackets without AM/PM
    ]
    
    pattern = None
    messages = []
    dates = []
    
    # Try each pattern until one works
    for pat in patterns:
        dates_found = re.findall(pat, data)
        if len(dates_found) > 0:
            pattern = pat
            messages = re.split(pat, data)[1:]
            dates = dates_found
            break
    
    # If no pattern matched, return empty dataframe
    if pattern is None or len(dates) == 0:
        return pd.DataFrame()
    
    # Ensure messages and dates have same length
    min_len = min(len(messages), len(dates))
    messages = messages[:min_len]
    dates = dates[:min_len]
    
    df = pd.DataFrame({'user_message': messages, 'message_date': dates})
    
    # Try multiple date formats
    date_formats = [
        '%d/%m/%y, %I:%M %p - ',  # DD/MM/YY, H:MM am/pm - (lowercase, 2-digit year)
        '%d/%m/%Y, %I:%M %p - ',  # DD/MM/YYYY, H:MM am/pm - (lowercase, 4-digit year)
        '%m/%d/%y, %I:%M %p - ',  # MM/DD/YY, H:MM am/pm - (lowercase, 2-digit year)
        '%m/%d/%Y, %I:%M %p - ',  # MM/DD/YYYY, H:MM am/pm - (lowercase, 4-digit year)
        '%d/%m/%Y, %H:%M - ',     # DD/MM/YYYY, HH:MM - (24-hour format)
        '%m/%d/%Y, %H:%M - ',     # MM/DD/YYYY, HH:MM - (24-hour format)
        '[%d/%m/%Y, %I:%M:%S %p]',
        '[%m/%d/%Y, %I:%M:%S %p]',
        '[%d/%m/%Y, %H:%M:%S]',
        '[%m/%d/%Y, %H:%M:%S]',
    ]
    
    df['date'] = None
    for fmt in date_formats:
        try:
            # Clean the date string if it has brackets
            date_series = df['message_date'].str.replace('[', '').str.replace(']', '')
            # Convert lowercase am/pm to uppercase for pandas (if format uses %p)
            if '%p' in fmt:
                date_series = date_series.str.replace(' am ', ' AM ', case=False)
                date_series = date_series.str.replace(' pm ', ' PM ', case=False)
            df['date'] = pd.to_datetime(date_series, format=fmt, errors='coerce')
            if df['date'].notna().sum() > 0:
                break
        except:
            continue
    
    # If date parsing failed, try automatic parsing
    if df['date'].isna().all():
        try:
            date_series = df['message_date'].str.replace('[', '').str.replace(']', '')
            # Convert lowercase am/pm to uppercase for pandas
            date_series = date_series.str.replace(' am ', ' AM ', case=False)
            date_series = date_series.str.replace(' pm ', ' PM ', case=False)
            df['date'] = pd.to_datetime(date_series, errors='coerce', infer_datetime_format=True)
        except:
            pass
    
    # Remove rows where date parsing failed
    df = df[df['date'].notna()].copy()
    
    if len(df) == 0:
        return pd.DataFrame()
    
    df.drop(columns=['message_date'], inplace=True)

    users = []
    messages = []
    for message in df['user_message']:
        entry = re.split('([\w\W]+?):\s', message)
        if entry[1:]:  # user name
            users.append(entry[1])
            messages.append(" ".join(entry[2:]))
        else:
            users.append('group_notification')
            messages.append(entry[0])

    df['user'] = users
    df['message'] = messages
    df.drop(columns=['user_message'], inplace=True)

    df['only_date'] = df['date'].dt.date
    df['year'] = df['date'].dt.year
    df['month_num'] = df['date'].dt.month
    df['month'] = df['date'].dt.month_name()
    df['day'] = df['date'].dt.day
    df['day_name'] = df['date'].dt.day_name()
    df['hour'] = df['date'].dt.hour
    df['minute'] = df['date'].dt.minute

    period = []
    for hour in df['hour']:
        if hour == 23:
            period.append(str(hour) + "-" + str('00'))
        elif hour == 0:
            period.append(str('00') + "-" + str(hour + 1))
        else:
            period.append(str(hour) + "-" + str(hour + 1))

    df['period'] = period

    return df