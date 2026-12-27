//! Multi-Monitor DPI-Aware In-RAM Win32 Screen Vision (`screen_vision.rs`).
//! Captures the active Windows virtual desktop strictly in memory (zero temp files) and returns
//! full `ScreenMetadata` so vision `[0..1000]` coordinates map to exact Win32 pixels even on
//! 125% / 150% / 200% DPI-scaled displays!

use std::io::Cursor;

use base64::engine::general_purpose::STANDARD as BASE64;
use base64::Engine;
use image::codecs::jpeg::JpegEncoder;
use image::imageops::FilterType;
use image::{DynamicImage, RgbaImage};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScreenMetadata {
    pub virtual_x: i32,
    pub virtual_y: i32,
    pub physical_width: u32,
    pub physical_height: u32,
    pub capture_width: u32,
    pub capture_height: u32,
    pub dpi_scale: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScreenCaptureFrame {
    pub width: u32,
    pub height: u32,
    pub bytes_len: usize,
    pub jpeg_b64: String,
    pub data_url: String,
    pub metadata: ScreenMetadata,
}

/// Maps normalized `[0..=1000]` vision coordinates back to exact physical Win32 virtual-desktop pixels.
pub fn normalized_to_physical_px(norm_x: f32, norm_y: f32, meta: &ScreenMetadata) -> (i32, i32) {
    let nx = (norm_x / 1000.0).clamp(0.0, 1.0);
    let ny = (norm_y / 1000.0).clamp(0.0, 1.0);
    let px = meta.virtual_x + ((meta.physical_width.saturating_sub(1)) as f32 * nx).round() as i32;
    let py = meta.virtual_y + ((meta.physical_height.saturating_sub(1)) as f32 * ny).round() as i32;
    (px, py)
}

/// Encodes an RGBA image cleanly into an in-RAM JPEG (`max_width = 1280px`, quality 78) with zero disk I/O.
pub fn encode_rgba_to_jpeg_frame_with_meta(
    rgba: RgbaImage,
    max_width: u32,
    virtual_x: i32,
    virtual_y: i32,
    dpi_scale: f32,
) -> Result<ScreenCaptureFrame, String> {
    let orig_w = rgba.width();
    let orig_h = rgba.height();
    let dyn_img = DynamicImage::ImageRgba8(rgba);
    let resized = if orig_w > max_width && max_width >= 320 {
        let new_h = ((orig_h as f64 * max_width as f64) / orig_w as f64).round() as u32;
        dyn_img.resize_exact(max_width, new_h.max(1), FilterType::Triangle)
    } else {
        dyn_img
    };

    let rgb = resized.to_rgb8();
    let (w, h) = (rgb.width(), rgb.height());
    let mut buf = Cursor::new(Vec::<u8>::with_capacity(96 * 1024));
    let mut enc = JpegEncoder::new_with_quality(&mut buf, 78);
    enc.encode_image(&rgb)
        .map_err(|e| format!("Screen JPEG encode failed: {e}"))?;
    let bytes = buf.into_inner();
    let bytes_len = bytes.len();
    let jpeg_b64 = BASE64.encode(&bytes);
    let data_url = format!("data:image/jpeg;base64,{jpeg_b64}");

    Ok(ScreenCaptureFrame {
        width: w,
        height: h,
        bytes_len,
        jpeg_b64,
        data_url,
        metadata: ScreenMetadata {
            virtual_x,
            virtual_y,
            physical_width: orig_w,
            physical_height: orig_h,
            capture_width: w,
            capture_height: h,
            dpi_scale,
        },
    })
}

pub fn encode_rgba_to_jpeg_frame(rgba: RgbaImage, max_width: u32) -> Result<ScreenCaptureFrame, String> {
    encode_rgba_to_jpeg_frame_with_meta(rgba, max_width, 0, 0, 1.0)
}

#[cfg(windows)]
pub fn capture_primary_screen_ram() -> Result<ScreenCaptureFrame, String> {
    use windows_sys::Win32::Graphics::Gdi::{
        BitBlt, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject, GetDC,
        GetDIBits, GetDeviceCaps, ReleaseDC, SelectObject, BITMAPINFO, BITMAPINFOHEADER, BI_RGB,
        DIB_RGB_COLORS, LOGPIXELSX, SRCCOPY,
    };
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        GetSystemMetrics, SM_CXSCREEN, SM_CXVIRTUALSCREEN, SM_CYSCREEN, SM_CYVIRTUALSCREEN,
        SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN,
    };

    // SAFETY: Standard Win32 GDI screen capture; all GDI objects are explicitly released before returning.
    let (rgba, vx, vy, dpi_scale) = unsafe {
        let mut vx = GetSystemMetrics(SM_XVIRTUALSCREEN);
        let mut vy = GetSystemMetrics(SM_YVIRTUALSCREEN);
        let mut width = GetSystemMetrics(SM_CXVIRTUALSCREEN);
        let mut height = GetSystemMetrics(SM_CYVIRTUALSCREEN);
        if width <= 0 || height <= 0 || width > 7680 || height > 4320 {
            vx = 0;
            vy = 0;
            width = GetSystemMetrics(SM_CXSCREEN);
            height = GetSystemMetrics(SM_CYSCREEN);
        }
        if width <= 0 || height <= 0 {
            return Err("Could not query monitor dimensions.".into());
        }
        let w = width as u32;
        let h = height as u32;

        let screen_dc = GetDC(std::ptr::null_mut());
        if screen_dc.is_null() {
            return Err("Win32 GetDC failed.".into());
        }
        let dpi_x = GetDeviceCaps(screen_dc, LOGPIXELSX as i32);
        let dpi_scale = if dpi_x >= 72 {
            (dpi_x as f32 / 96.0).clamp(1.0, 3.0)
        } else {
            1.0
        };

        let mem_dc = CreateCompatibleDC(screen_dc);
        if mem_dc.is_null() {
            ReleaseDC(std::ptr::null_mut(), screen_dc);
            return Err("Win32 CreateCompatibleDC failed.".into());
        }
        let bmp = CreateCompatibleBitmap(screen_dc, width, height);
        if bmp.is_null() {
            DeleteDC(mem_dc);
            ReleaseDC(std::ptr::null_mut(), screen_dc);
            return Err("Win32 CreateCompatibleBitmap failed.".into());
        }

        let old_obj = SelectObject(mem_dc, bmp);
        let blit_ok = BitBlt(mem_dc, 0, 0, width, height, screen_dc, vx, vy, SRCCOPY);

        let mut bmi = BITMAPINFO {
            bmiHeader: BITMAPINFOHEADER {
                biSize: std::mem::size_of::<BITMAPINFOHEADER>() as u32,
                biWidth: width,
                biHeight: -height, // top-down DIB
                biPlanes: 1,
                biBitCount: 32,
                biCompression: BI_RGB,
                biSizeImage: 0,
                biXPelsPerMeter: 0,
                biYPelsPerMeter: 0,
                biClrUsed: 0,
                biClrImportant: 0,
            },
            bmiColors: [std::mem::zeroed(); 1],
        };

        let mut bgra = vec![0u8; (w as usize) * (h as usize) * 4];
        let lines = if blit_ok != 0 {
            GetDIBits(
                mem_dc,
                bmp,
                0,
                h,
                bgra.as_mut_ptr() as *mut _,
                &mut bmi,
                DIB_RGB_COLORS,
            )
        } else {
            0
        };

        SelectObject(mem_dc, old_obj);
        DeleteObject(bmp);
        DeleteDC(mem_dc);
        ReleaseDC(std::ptr::null_mut(), screen_dc);

        if blit_ok == 0 || lines == 0 {
            return Err("Win32 screen BitBlt/GetDIBits capture returned no pixels.".into());
        }

        for px in bgra.chunks_exact_mut(4) {
            px.swap(0, 2);
            px[3] = 255;
        }
        let img = RgbaImage::from_raw(w, h, bgra)
            .ok_or_else(|| "Failed building RGBA screen buffer.".to_string())?;
        (img, vx, vy, dpi_scale)
    };

    encode_rgba_to_jpeg_frame_with_meta(rgba, 1280, vx, vy, dpi_scale)
}

#[cfg(not(windows))]
pub fn capture_primary_screen_ram() -> Result<ScreenCaptureFrame, String> {
    Err("Native GDI screen capture is only supported on Windows.".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn encodes_and_maps_dpi_virtual_coordinates_accurately() {
        let img = RgbaImage::from_fn(1920, 1080, |x, y| {
            image::Rgba([(x % 255) as u8, (y % 255) as u8, 120, 255])
        });
        let frame = encode_rgba_to_jpeg_frame_with_meta(img, 1280, -1920, 0, 1.25).unwrap();
        assert_eq!(frame.width, 1280);
        assert_eq!(frame.height, 720);
        assert_eq!(frame.metadata.physical_width, 1920);
        assert_eq!(frame.metadata.virtual_x, -1920);
        let (px, py) = normalized_to_physical_px(500.0, 500.0, &frame.metadata);
        assert!((px - (-960)).abs() <= 2);
        assert!((py - 540).abs() <= 2);
    }
}
