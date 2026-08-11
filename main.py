import requests
import pandas
import smtplib



SENDER_EMAIL: str
TO_EMAIL: str
PASSWORD: str
LATITUDE: float
LONGITUDE: float

# Api url
mainURL = "https://api.open-meteo.com/v1/forecast"

# What I want to be returned
payload = {"latitude": LATITUDE, "longitude": LONGITUDE, "hourly": ["precipitation_probability", "temperature_2m", "precipitation_probability", "weather_code"], "timezone": "auto", "forecast_days": 1}

# Didn't try using ai so these are some values to try and sort the temperature
temperatureRanges = {"freezing": [-100, 5], "cold": [5, 15], "normal": [15, 25], "hot": [25, 33], "scorching": [33, 50]}
tempMessages = {"freezing": "Remember to dress heavily today and be careful not to catch a cold.", "normal": "You're safe with just a sweater, but it's up to you", "cold": "Don't forget your jacket today, because you'll need it.", "hot": "Do you miss ice cream? Feels like you're safe to indulge.","scorching": "Need to keep cool somehow. Remember that as you go on with your day."}

# Write some messages in case of weather phenomena, detected using the wmo codes
phenomenaMessages = {(45, 48): "Fog is expected around %s, so be careful when driving.", tuple(list(range(51, 67)) + [80, 81, 82]): "If you plan on going out around %s, you should take an umbrella", (71, 73, 75, 77, 85, 86): "I hope you like snowmen, because around %s it should snow", (95, 96, 99): "Be careful because around %s a storm might unravel"}

# time periods
timePeriods = {"morning": range(0, 13), "noon": range(13, 17), "afternoon": range(17, 20), "evening": range(20, 22), "night": range(22, 24)}

message = ""

response = None
for i in range(5):
    try:
        response = requests.get(url=mainURL, params=payload)
    except:
        continue
    else:
        if response.status_code == 200:
            break
        else:
            response = None

if response != None:

    dictionary = response.json()
    df = pandas.DataFrame(data=dictionary["hourly"])
    df["time"] = pandas.to_datetime(df["time"])

    importantHours = df[8:21]
    # temperature check
    averageTemp = importantHours["temperature_2m"].mean()
    for temperatureRange in temperatureRanges:
        if averageTemp >= temperatureRanges[temperatureRange][0] and averageTemp < temperatureRanges[temperatureRange][1]:
            temperatureChar = temperatureRange
            break
    weatherCodes = importantHours["weather_code"].to_dict()
    # study expected phenomena


    # Just to ease the confusion: this is a dict that has as keys the keys of phenomenaMessages and as values the time periods that those phenomena messages happen
    periodsNoted = {}
    message += "Hey boss, I hope you have a great day today, and I hope I can help you with that!\nLet's start with the easy things first\n"
    message += f"\nToday will be {temperatureChar}.\n{tempMessages[temperatureChar]}\n"
    message += f"Highest tempeature will be {importantHours["temperature_2m"].max()}°C, lowest will be {importantHours["temperature_2m"].min()}°C, with and average of {round(averageTemp, 1)}°C\n"
    message += "Now let's see if we got any surprises to expect...\n"
    for codeTime in weatherCodes:
        if weatherCodes[codeTime] > 4:
            for codeRange in phenomenaMessages:
                # The phenomenon is happening at that hour
                if weatherCodes[codeTime] in codeRange:
                    # Check if codeRange already cycled through because it is a dict with keys pointing to a list
                    if codeRange in periodsNoted.keys():
                        for timeRange in timePeriods:
                            if codeTime in timeRange and not timeRange in periodsNoted[codeRange]:
                                periodsNoted[codeRange].append(timePeriods[timeRange])
                    else:
                        for timeRange in timePeriods:
                            if codeTime in timeRange:
                                periodsNoted[codeRange] = [timePeriods[timeRange]]
    # Now to augment the message based on the phenomena that have been tracked:
    if len(list(periodsNoted.keys())) > 0:
        for code in periodsNoted:
            message += phenomenaMessages[code] % ", ".join(periodsNoted[code])
            message += "\n"
    else:
        message += "Huh? It seems that the only surprise is that you are not going to be surprised by the weather"
    with smtplib.SMTP("smtp.gmail.com") as connection:
        connection.starttls()
        connection.login(user=SENDER_EMAIL, password=PASSWORD)

        connection.sendmail(from_addr=SENDER_EMAIL, to_addrs=TO_EMAIL, msg=f"Weather today\n\n{message}".encode("utf-8"))
# print(importantHours["weather_code"])