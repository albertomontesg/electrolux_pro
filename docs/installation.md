# Installation, Parameters & Removal

## Prerequisites

1. Pair your Electrolux, AEG, Frigidaire, or Husqvarna appliances in the official mobile app (**Electrolux**, **My AEG Kitchen**, **My AEG Care**, or **Frigidaire**).
2. Create an account and sign in at the [Electrolux Group Developer Portal](https://developer.electrolux.one) using the **same email/account** as your mobile app.
3. Generate an **API Key**, **Access Token**, and **Refresh Token** at [developer.electrolux.one/generateToken](https://developer.electrolux.one/generateToken).

> **Important:** Refresh tokens are single-use and automatically rotated by `electrolux_pro`. Do not reuse the same token pair across two running integrations simultaneously.

---

## Installing via HACS

1. In Home Assistant, open **HACS → Integrations**.
2. Click the menu (`⋮`) in the top-right corner and select **Custom repositories**.
3. Enter `https://github.com/albertomontesg/electrolux_pro`, choose category **Integration**, and click **Add**.
4. Find **Electrolux Pro** in HACS, click **Download**, and restart Home Assistant.

---

## Configuration & Installation Parameters

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Electrolux Pro** and submit the form:

| Parameter | Required | Description |
| :--- | :---: | :--- |
| **API Key** | Yes | Developer Portal API key generated for your Electrolux account. |
| **Access Token** | Yes | Initial OAuth access token paired with your API key. |
| **Refresh Token** | Yes | Initial single-use OAuth refresh token; rotated and persisted automatically by Home Assistant. |

Credentials are validated against the Electrolux API before the config entry is created. Duplicate entries for the same Electrolux account are prevented automatically via your account's unique user ID.

---

## Reconfiguration & Reauthentication

- **Reconfigure:** Go to **Settings → Devices & Services → Electrolux Pro → `⋮` → Reconfigure** to rotate your API key or tokens in place without losing entities, areas, labels, or Recorder history.
- **Reauthentication:** If the Electrolux API returns `401`/`403` (for example, after revoking a key or expired refresh token), Home Assistant automatically creates a Reauthentication prompt. Submitting fresh credentials for the same account resumes operation seamlessly.

---

## Removal Instructions

1. Go to **Settings → Devices & Services → Electrolux Pro**.
2. Click `⋮` next to the config entry and select **Delete**.
3. *(Optional)* Remove **Electrolux Pro** from **HACS → Integrations** and restart Home Assistant.
4. *(Optional)* Revoke the API key in the [Electrolux Group Developer Portal](https://developer.electrolux.one) if you no longer use it.
