'''
Construction et cleaning des données des 51 centrales du Brésil
- on garde 1 point toutes les heures (plutôt que toutes les 15min)
- on aggrège les données sur la station entière et à l'heure
- sélection de certaines colonnes
- cycliser les données temporelles
'''
import sys
import os
sys.path.append(os.path.abspath('..'))
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np
from config import LIST_FICHIER

def construct_dataset(path_folder_inverter:str, path_folder_meteo:str, path_file_metadata:str, list_file: list[str] | None = None):
#####################################
# Liste des 51 centrales "-" PS_015
#####################################
    if not list_file:
        list_fichier = []
        for i in range(51):
            if i+1 < 10:
                fichier_i = f"PS_00{i+1}.csv"
            else:
                fichier_i = f"PS_0{i+1}.csv"
            list_fichier.append(fichier_i)
    else:
        list_fichier = list_file

    list_fichier.remove("PS_015.csv")

#####################################
# Création du dataset inverter_df
#####################################
    # concaténation des 51 fichiers
    for i, i_inv in enumerate(list_fichier):
        inv_i_df = pd.read_csv(f"{path_folder_inverter}{i_inv}")
        if i == 0:
            inverter_df = inv_i_df
        else:
            inverter_df = pd.concat([inverter_df, inv_i_df], axis=0)

    # préparation des données temporelles
    inverter_df['datetime'] = pd.to_datetime(inverter_df['datetime'])

    inverter_df['minute'] = inverter_df['datetime'].dt.minute
    inverter_df['hour'] = inverter_df['datetime'].dt.hour
    inverter_df['month'] = inverter_df['datetime'].dt.month
    inverter_df['dayofyear'] = inverter_df['datetime'].dt.dayofyear
            # on ne garde que les lignes associées aux heures "rondes"
    inv_bool_mask = inverter_df['minute'] == 0
    inverter_df = inverter_df[inv_bool_mask]

#####################################
# Création du dataset meteo_df provenant des centrales
#####################################
    # concaténation des 51 fichiers
    for i, i_inv in enumerate(list_fichier):
        meteo_i_df = pd.read_csv(f"{path_folder_meteo}{i_inv}")
        if i == 0:
            meteo_df = meteo_i_df
        else:
            meteo_df = pd.concat([meteo_df, meteo_i_df], axis=0)

        # préparation des données temporelles
    meteo_df['datetime'] = pd.to_datetime(meteo_df['datetime'])

# Création de dataset metadata_df
    metadata_df = pd.read_csv(path_file_metadata)
    metadata_df.head()

#####################################
# Création du dataset complet
#####################################
    # jointure entre inverter_df et meteo_df
    axe1_complet_df = pd.merge(inverter_df, meteo_df,
                                on=['ps_id', 'datetime'],
                                how='inner')

    # jointure avec metadata_df
    axe1_complet_df = pd.merge(axe1_complet_df, metadata_df, left_on='ps_id', right_on='id', how='inner')

#####################################
# Nettoyage du dataset complet
#####################################
    # Sélection des colonnes à garder
    list_col_a_garder = ['datetime',
    'ps_id',
    'inverter_id',
    'total_active_power_w',
    'ambient_temperature_celsius',
    'panel_temperature_celsius',
    'ghi_irradiance_wm2',
    'poa_irradiance_wm2',
    'wind_speed_ms',
    'battery_voltage',
    'brazil_federative_unit',
    'is_panel_bifacial',
    'nominal_power_mw',
    'number_of_panels',
    'panel_area_mm2',
    'panel_bifaciality_coefficient',
    'panel_efficiency_percentage',
    'panel_temperature_coefficient',
    'structure_type',
    'minute',
    'hour',
    'month',
    'dayofyear']

    # création du dataset
    axe1_nettoye_df = axe1_complet_df[list_col_a_garder]

    # traitement de poa_irradiance_wm2
        # supprimer toutes les lignes avec valeurs null
    bool_mask_null = axe1_nettoye_df['poa_irradiance_wm2'].notna()
    axe1_nettoye_df = axe1_nettoye_df[bool_mask_null]
        # Modification des valeurs négatives : = 0 si poa_irradiance_wm2 < 0
    bool_mask_0 = axe1_nettoye_df['poa_irradiance_wm2'] < 0
    axe1_nettoye_df.loc[bool_mask_0, 'poa_irradiance_wm2'] = 0.0

    # traitement de total_active_power_w
        # Modification des valeurs négatives : = 0 si irradiance = 0
    bool_mask_p0 = axe1_nettoye_df['poa_irradiance_wm2'] == 0
    axe1_nettoye_df.loc[bool_mask_p0, 'total_active_power_w'] = 0.0
        # supprime les null si irradiance > 0
    bool_mask_pnull = (axe1_nettoye_df['total_active_power_w'].isnull()) & (axe1_nettoye_df['poa_irradiance_wm2'] > 0)
    axe1_nettoye_df = axe1_nettoye_df[~bool_mask_pnull]

    # agrégation au niveau de la centrale
        # règles d'aggrégation
    def regle_agg(dataframe: pd.DataFrame) -> dict:
        col_list = dataframe.columns
        regle_agg_dict = {}
        for col in col_list:
            if col in ['ps_id', 'datetime', 'inverter_id']:
                continue
            if col == 'total_active_power_w':
                regle_agg_dict['total_active_power_w'] = 'sum'
            elif col == 'internal_temperature_celsius':
                regle_agg_dict['internal_temperature_celsius'] = 'mean'
            else:
                regle_agg_dict[col] = 'first'
        return regle_agg_dict
        # Sommer les puissances sur les inverters
    axe1_nettoye_df = axe1_nettoye_df\
        .groupby(['ps_id', 'datetime'], as_index=False)\
        .agg(regle_agg(axe1_nettoye_df))\
        .reset_index(drop=True)

    # traitement de ambient_temperature_celsius, panel_temperature_celsius, wind_speed_ms, battery_voltage
        # supprimer toutes les lignes avec valeurs null
    def null_a_suppr(col_null_list: list[str], dataframe: pd.DataFrame) -> dict:
        for col in col_null_list:
            bool_mask = dataframe[col].notna()
            dataframe = dataframe[bool_mask]
        return dataframe
    col_null_list = ['ambient_temperature_celsius', 'panel_temperature_celsius', 'wind_speed_ms', 'battery_voltage']
    axe1_nettoye_df = null_a_suppr(col_null_list, axe1_nettoye_df)
        # Modifier les valeurs < 0 : = 0 si wind_speed_ms ou battery_voltage < 0
    def negatif_a_modifier(col_neg_list: list[str], dataframe: pd.DataFrame) -> dict:
        for col in col_neg_list:
            bool_mask = dataframe[col] < 0
            dataframe.loc[bool_mask, col] = 0.0
        return dataframe
    col_neg_list = ['wind_speed_ms', 'battery_voltage']
    axe1_nettoye_df = negatif_a_modifier(col_neg_list, axe1_nettoye_df)

    # traitement des colonnes de temps à cycliser
        # Conversion de timestamp
    axe1_nettoye_df['datetime'] = pd.to_datetime(axe1_nettoye_df['datetime'])
    axe1_nettoye_df = axe1_nettoye_df.sort_values('datetime').reset_index(drop=True)
            # Cycle journalier (24 heures)
    axe1_nettoye_df['hour_sin'] = np.sin(2 * np.pi * axe1_nettoye_df['hour'] / 24)
    axe1_nettoye_df['hour_cos'] = np.cos(2 * np.pi * axe1_nettoye_df['hour'] / 24)
            # Cycle annuel via le mois (12 mois)
    axe1_nettoye_df['month_sin'] = np.sin(2 * np.pi * axe1_nettoye_df['month']/ 12)
    axe1_nettoye_df['month_cos'] = np.cos(2 * np.pi * axe1_nettoye_df['month'] / 12)
            # Alternative encore plus fine que le mois : le jour de l'année (365.25 jours)
    axe1_nettoye_df['day_sin'] = np.sin(2 * np.pi * axe1_nettoye_df['dayofyear'] / 365.25)
    axe1_nettoye_df['day_cos'] = np.cos(2 * np.pi * axe1_nettoye_df['dayofyear'] / 365.25)
            # suppression des colonnes dont on n'a plus besoin
    axe1_nettoye_df = axe1_nettoye_df.drop(columns=['minute', 'hour', 'month', 'dayofyear'])

    # Calcul de la puissance au m2 de panneaux solaires
    axe1_nettoye_df['power_m2'] = axe1_nettoye_df['total_active_power_w'] / ((axe1_nettoye_df['panel_area_mm2']/10000) * axe1_nettoye_df['number_of_panels'])

    # traitement de de ghi_irradiance_wm2
    bool_mask_giw_0 = axe1_nettoye_df['ghi_irradiance_wm2'] < 0
    axe1_nettoye_df.loc[bool_mask_giw_0, 'ghi_irradiance_wm2'] = 0.0

    ## traitement de panel_temperature_celsius
        # Nettoyer d'abord ambient_temperature_celsius (pour éviter d'injecter des valeurs aberrantes comme 630)
    mask_tamb = (axe1_nettoye_df['ambient_temperature_celsius'] < -50) | (axe1_nettoye_df['ambient_temperature_celsius'] > 100)
    axe1_nettoye_df.loc[mask_tamb, 'ambient_temperature_celsius'] = axe1_nettoye_df.loc[~mask_tamb, 'ambient_temperature_celsius'].median()
        # Remplacer les valeurs > 100 °C par la médiane des données valides
    bool_mask_ptc = axe1_nettoye_df['panel_temperature_celsius'] > 100
    axe1_nettoye_df.loc[bool_mask_ptc, 'panel_temperature_celsius'] = axe1_nettoye_df.loc[~bool_mask_ptc, 'panel_temperature_celsius'].median()
        # Remplacer les valeurs basses aberrantes (< -50 °C au lieu de < 50 °C) par Tamb nettoyée
    bool_mask_ptc_2 = axe1_nettoye_df['panel_temperature_celsius'] < -50
    axe1_nettoye_df.loc[bool_mask_ptc_2, 'panel_temperature_celsius'] = axe1_nettoye_df.loc[bool_mask_ptc_2, 'ambient_temperature_celsius']


    ## traitement de ambient_temperature_celsius
    bool_mask_atc = axe1_nettoye_df['ambient_temperature_celsius'] > 100
    axe1_nettoye_df.loc[bool_mask_atc, 'ambient_temperature_celsius'] = axe1_nettoye_df['ambient_temperature_celsius'].median() ## médiane du dataset complet ##

    return axe1_nettoye_df
