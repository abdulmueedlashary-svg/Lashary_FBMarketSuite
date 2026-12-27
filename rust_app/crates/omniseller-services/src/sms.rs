use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::shared_http_client;
use omniseller_core::security::redact_sensitive_text;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SmsBalanceResponse {
    pub ok: bool,
    pub balance: f64,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SmsOrderResponse {
    pub ok: bool,
    pub order_id: String,
    pub masked_phone: String,
    pub raw_phone: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SmsCodeResponse {
    pub ok: bool,
    pub ready: bool,
    pub code: String,
    pub message: String,
}

pub struct SmsClient {
    api_key: String,
    http: reqwest::Client,
}

impl SmsClient {
    const BASE_URL: &'static str = "https://api.smsotps.com/api";

    pub fn new(api_key: impl Into<String>) -> Self {
        Self {
            api_key: api_key.into().trim().to_string(),
            http: shared_http_client().clone(),
        }
    }

    pub async fn get_balance(&self) -> SmsBalanceResponse {
        if self.api_key.is_empty() {
            return SmsBalanceResponse {
                ok: false,
                balance: 0.0,
                message: "SMS API key is not configured.".to_string(),
            };
        }
        match self.request_json("GET", "user/balance", None).await {
            Ok(v) => {
                let bal = v
                    .get("balance")
                    .or_else(|| v.get("data").and_then(|d| d.get("balance")))
                    .and_then(|x| x.as_f64().or_else(|| x.as_str().and_then(|s| s.parse().ok())));
                if let Some(balance) = bal {
                    SmsBalanceResponse {
                        ok: true,
                        balance,
                        message: "Connected".to_string(),
                    }
                } else {
                    SmsBalanceResponse {
                        ok: false,
                        balance: 0.0,
                        message: redact_sensitive_text(
                            v.get("message").and_then(|m| m.as_str()).unwrap_or("Unable to fetch balance"),
                        ),
                    }
                }
            }
            Err(err) => SmsBalanceResponse {
                ok: false,
                balance: 0.0,
                message: err,
            },
        }
    }

    pub async fn order_number(&self, service: &str, country: &str) -> SmsOrderResponse {
        if self.api_key.is_empty() {
            return SmsOrderResponse {
                ok: false,
                order_id: String::new(),
                masked_phone: String::new(),
                raw_phone: String::new(),
                message: "SMS API key is not configured.".to_string(),
            };
        }
        let body = json!({
            "service": service.to_ascii_lowercase(),
            "country": country.to_ascii_uppercase(),
        });
        match self.request_json("POST", "number/order", Some(body)).await {
            Ok(v) => {
                let data = v.get("data").unwrap_or(&v);
                let order_id = data
                    .get("id")
                    .or_else(|| data.get("order_id"))
                    .and_then(|x| x.as_str().map(ToString::to_string).or_else(|| x.as_i64().map(|n| n.to_string())))
                    .unwrap_or_default();
                let phone = data
                    .get("number")
                    .or_else(|| data.get("phone"))
                    .and_then(|x| x.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                if !phone.is_empty() {
                    SmsOrderResponse {
                        ok: true,
                        order_id,
                        masked_phone: mask_phone(&phone),
                        raw_phone: phone,
                        message: "Temporary number allocated.".to_string(),
                    }
                } else {
                    SmsOrderResponse {
                        ok: false,
                        order_id: String::new(),
                        masked_phone: String::new(),
                        raw_phone: String::new(),
                        message: redact_sensitive_text(
                            v.get("message").and_then(|m| m.as_str()).unwrap_or("Failed ordering number"),
                        ),
                    }
                }
            }
            Err(err) => SmsOrderResponse {
                ok: false,
                order_id: String::new(),
                masked_phone: String::new(),
                raw_phone: String::new(),
                message: err,
            },
        }
    }

    pub async fn check_sms_code(&self, order_id: &str) -> SmsCodeResponse {
        if self.api_key.is_empty() || order_id.trim().is_empty() {
            return SmsCodeResponse {
                ok: false,
                ready: false,
                code: String::new(),
                message: "API key and order ID required.".to_string(),
            };
        }
        let encoded_id = urlencoding::encode(order_id.trim());
        let ep = format!("number/status/{encoded_id}");
        match self.request_json("GET", &ep, None).await {
            Ok(v) => {
                let data = v.get("data").unwrap_or(&v);
                let code = data
                    .get("code")
                    .or_else(|| data.get("otp"))
                    .and_then(|x| x.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                if !code.is_empty() {
                    SmsCodeResponse {
                        ok: true,
                        ready: true,
                        code,
                        message: "OTP code received.".to_string(),
                    }
                } else {
                    SmsCodeResponse {
                        ok: true,
                        ready: false,
                        code: String::new(),
                        message: "Waiting for SMS delivery...".to_string(),
                    }
                }
            }
            Err(err) => SmsCodeResponse {
                ok: false,
                ready: false,
                code: String::new(),
                message: err,
            },
        }
    }

    async fn request_json(&self, method: &str, endpoint: &str, payload: Option<Value>) -> Result<Value, String> {
        let url = format!("{}/{}", Self::BASE_URL, endpoint.trim_start_matches('/'));
        let mut req = match method {
            "POST" => self.http.post(&url),
            _ => self.http.get(&url),
        };
        req = req
            .bearer_auth(&self.api_key)
            .header("Accept", "application/json")
            .header("User-Agent", "OmniSeller-Rust/2.0");
        if let Some(body) = payload {
            req = req.json(&body);
        }
        let resp = req
            .timeout(std::time::Duration::from_secs(15))
            .send()
            .await
            .map_err(|e| format!("SMS network error: {}", redact_sensitive_text(&e.to_string())))?;
        let status = resp.status();
        let text = resp.text().await.unwrap_or_default();
        let parsed = serde_json::from_str::<Value>(&text)
            .map_err(|_| format!("Invalid SMS response (HTTP {status}): {}", redact_sensitive_text(&text)))?;
        if !status.is_success() {
            let msg = parsed
                .get("message")
                .or_else(|| parsed.get("error"))
                .and_then(|v| v.as_str())
                .unwrap_or("SMS provider rejected request");
            return Err(format!("SMS HTTP {status}: {}", redact_sensitive_text(msg)));
        }
        Ok(parsed)
    }
}

pub fn mask_phone(phone: &str) -> String {
    let digits: String = phone.chars().filter(|c| c.is_ascii_digit()).collect();
    if digits.len() <= 4 {
        return "****".to_string();
    }
    format!("***{}", &digits[digits.len() - 4..])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn masks_phone_numbers_safely() {
        assert_eq!(mask_phone("+15551234567"), "***4567");
        assert_eq!(mask_phone("123"), "****");
    }
}
