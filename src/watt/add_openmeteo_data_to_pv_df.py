import pandas as pd

from .get_openmeteo_data import get_openmeteo_data

# Dictionnaire de correspondance : ps_id -> (latitude, longitude))
PS_LOCATIONS: dict[str, tuple[float, float]] = {
    "PS_004": (-23.5505, -46.6333), # sao paulo (SP)
    "PS_005": (-16.68, -49.25), #goiania (GO)
    "PS_015": (-19.9208, -43.9378), #belo horizonte (MG)
    "PS_025": (-23.5505, -46.6333), # sao paulo (SP)
    "PS_035": (-23.5505, -46.6333), # sao paulo (SP)
    "PS_045": (-20.4435, -54.6478), #campo grande (MS)

}

def get_location_dates_df (df):
    """
    This function extracts the location data of all pv field from ps_id column
    and returns a dictionary with the location name , corresponding latitude &
    longitude + date interval for the recordings
    """

    info_by_location = {}

    loc_ids = df["ps_id"].dropna().unique()

    for location in loc_ids:
        sub_df = df[df["ps_id"] == location]

        start_date = sub_df["datetime"].min()
        end_date = sub_df["datetime"].max()

        latitude = PS_LOCATIONS[location][0]
        longitude = PS_LOCATIONS[location][1]

        info_by_location[location] = {
            "start_date": start_date,
            "end_date": end_date,
            "latitude": latitude,
            "longitude": longitude,
        }
    return info_by_location



def merged_df_per_location(df):
    """
    Takes the df of pv field weather data and returns a list with merged
    dataframes (weather data of pv field and weather data from open meteo api)
    /!\ needs to have the columns datetime and "ps_id"
    """

    df_merged = pd.DataFrame()

    all_locations = df["ps_id"].unique() #identification of all the locations (=different datasets we have )

    info_by_location = get_location_dates_df(df)

    #loops over the different locations
    for i, location in enumerate(all_locations) :

        #gets the start date, end date , latitude and longitude for all the locations
        info = info_by_location[location]

        #gets the dataset of the solar farm at the selected location
        df_pv = df[df["ps_id"] == location]

        #extracts the dataset from open meteo (function in get_openmeteo_data.py)
        df_meteo = get_openmeteo_data(start_date=info["start_date"],
                    end_date=info["end_date"],
                    latitude=info["latitude"],
                    longitude = info["longitude"])

        #merges the 2 datasets
        merged_dataset = df_pv.merge(df_meteo,how = "inner", left_on="datetime", right_on="time")

        if i == 0 :
            df_merged = merged_dataset

        else :
            df_merged = pd.concat([df_merged, merged_dataset],axis=0)

    return df_merged
