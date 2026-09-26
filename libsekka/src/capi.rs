//! C ABIバインディング
//!
//! libsekkaの機能をC ABIとして公開する。
//! unsafeブロックはこのモジュールに限定する。
//!
//! すべてのFFI関数は `catch_unwind` でパニックを捕捉し、
//! FFI境界を越えてパニックが伝播しないようにする。
//! NULLポインタを受け取った場合は安全にno-opで処理する。

use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int};
use std::panic::catch_unwind;
use std::ptr;
use std::slice;
use std::sync::Arc;

use crate::context::{ConversionState, SekkaContext};
use crate::dictionary::immutable_dict::ImmutableFileDict;
use crate::dictionary::user_dict::UserDict;
use crate::dictionary::{DictError, Dictionary};

/// Ctrl+英字キーの判定ヘルパー
///
/// fcitx5はCtrl+英字を大文字のkeysymに正規化するため、小文字・大文字の
/// 両方のkeysymを受け付ける必要がある（D-09、RESEARCH Pitfall 4）。
fn ctrl_letter(keysym: u32, lower: u8) -> bool {
    let upper = lower.to_ascii_uppercase();
    keysym == lower as u32 || keysym == upper as u32
}

/// Ctrl修飾ビット（fcitx5の`KeyState::Ctrl`と同じ値）
const MOD_CTRL: u32 = 0x4;
/// Alt修飾ビット（fcitx5の`KeyState::Alt`と同じ値）
const MOD_ALT: u32 = 0x8;
/// Super修飾ビット（fcitx5の`KeyState::Super`と同じ値）
const MOD_SUPER: u32 = 0x40;

/// 修飾キー単独の押下かどうかを判定する（D-03）
///
/// Shift_L〜Hyper_R（0xFFE1-0xFFEE）、ISO_Lock〜ISO_Level5_Lock
/// （0xFE01-0xFE13、ISO_Level3_Shift 0xFE03を含む）、Mode_switch
/// （0xFF7E）、Num_Lock（0xFF7F）が対象。これらは状態・バッファ・
/// 直前確定を一切変えず、未消費として扱う。
fn is_modifier_keysym(keysym: u32) -> bool {
    (0xFFE1..=0xFFEE).contains(&keysym)
        || (0xFE01..=0xFE13).contains(&keysym)
        || keysym == 0xFF7E
        || keysym == 0xFF7F
}

/// ローマ字バッファに溜める対象の文字キーかどうかを判定する（D-03/D-20/D-21）
///
/// ASCIIの`a`-`z`、`A`-`Z`、`0`-`9`、長音記号`-`（romaji.rsの規則により`ー`になる）
/// に加え、本家`sekka-skip-chars`（`emacs/sekka.el:122`）から本家で別の変換分岐を
/// 持つ文字（`=`のフレーズ検索、`` ` ``/`+`の送り仮名マーカー、いずれも未実装の
/// ため今回は受け入れない）を除いた記号`.` `,` `@` `:` `!` `[` `]` `?` `;` `'`が
/// ローマ字文字（D-20/D-21）。数字は本家の数字変換分岐（D-21、`InputShape::NumberOnly`
/// / `NumberPrefixed`）と同時に受け入れる。上記以外の記号・空白はすべて非文字キー。
fn is_romaji_char(keysym: u32) -> bool {
    matches!(
        keysym,
        0x30..=0x39 // 0-9
            | 0x41..=0x5A
            | 0x61..=0x7A
            | 0x2E // .
            | 0x2C // ,
            | 0x40 // @
            | 0x3A // :
            | 0x21 // !
            | 0x5B // [
            | 0x5D // ]
            | 0x3F // ?
            | 0x3B // ;
            | 0x27 // '
    ) || keysym == b'-' as u32
}

/// 選び直し中（Selecting状態）のキー分岐（D-09）
///
/// Alt/Superのいずれかが立っていれば判定せずfalse（その他のキー扱い）。
/// D-09の明示的なキー表をすべて判定し切ってから、該当なしをfalseで返す
/// （RESEARCH Pitfall 5: `q`の判定順を含め、キー表を先にすべて判定し
/// 切ってから「その他のキー」に落とす構造にする）。
/// falseを返した場合の「その他のキー」処理（confirmしてから同じキーを
/// dispatch_inputに回す）は呼び出し元（`sekka_context_process_key_event`）
/// が行う。
fn handle_selecting_key(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> bool {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
    if other {
        return false;
    }

    if ctrl {
        if ctrl_letter(keysym, b'j') || ctrl_letter(keysym, b'n') {
            ctx.ctx.next_candidate();
            return true;
        }
        if ctrl_letter(keysym, b'p') {
            ctx.ctx.prev_candidate();
            return true;
        }
        if ctrl_letter(keysym, b'm') {
            ctx.ctx.confirm();
            return true;
        }
        if ctrl_letter(keysym, b'g') {
            ctx.ctx.cancel();
            return true;
        }
        if ctrl_letter(keysym, b'a') {
            ctx.ctx.select_kanji();
            return true;
        }
        if ctrl_letter(keysym, b'u') {
            ctx.ctx.select_hiragana();
            return true;
        }
        if ctrl_letter(keysym, b'i') || ctrl_letter(keysym, b'k') {
            ctx.ctx.select_katakana();
            return true;
        }
        if ctrl_letter(keysym, b'l') {
            ctx.ctx.select_hankaku();
            return true;
        }
        if ctrl_letter(keysym, b'e') {
            ctx.ctx.select_zenkaku();
            return true;
        }
        return false;
    }

    if keysym == 0x20 {
        ctx.ctx.next_candidate();
        return true;
    }
    if keysym == 0xFF0D || keysym == 0xFF8D {
        ctx.ctx.confirm();
        return true;
    }
    if keysym == 0xFF1B || keysym == b'q' as u32 {
        ctx.ctx.cancel();
        return true;
    }

    false
}

/// 入力中（Input状態）のキー分岐（D-03/D-12/D-13）
///
/// トリガー（変換開始/選び直し開始/次候補）は`sekka_context_trigger()`
/// （D-110）に分離されており、この関数はもう呼ばない。かつてはCtrl-Jを
/// ここでハードコードして`process_key('\0', true)`へ委譲していたが、
/// D-108（トリガーキーを`Key::checkKeyList`でC++側が判定し、一致したキーは
/// `sekka_context_trigger()`へ、それ以外はこの関数へ渡す）の導入により、
/// 「トリガーキーかどうか」はC++側の設定（`SekkaConfig::triggerKey`）だけが
/// 決める。この関数に渡ってくる時点で、そのキーはトリガーではないと確定して
/// いる（デフォルト設定のCtrl-Jも、C++側でトリガーに一致すれば
/// `sekka_context_trigger()`へ回るため、ここには来ない）。したがって
/// **文字通りのCtrl-Jであっても**特別扱いせず、他のCtrl+英字キーと同じく
/// 下記の「それ以外」の分岐（ローマ字のまま確定して転送、D-03）に落ちる。
/// これによりTriggerKeyを変更した直後は旧Ctrl-Jで変換が起きなくなる
/// （D-106/D-108/D-111のE2Eで固定）。
///
/// 以下はすべて非トリガーキーの処理: まず`flush_last_commit`で未送信の
/// 確定表示候補を1回だけコミットしてから処理する（D-12:
/// 「トリガー以外のすべてのキー=コミットしてそのキーをアプリへ転送」の
/// 唯一の規則）。BackSpaceはフラッシュ済みならそのまま転送し（D-13）、
/// 未フラッシュならプリエディット編集、ローマ字文字キーはバッファへ蓄積、
/// それ以外の非文字キーはローマ字のまま確定するかフラッシュ結果を転送する。
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // D-12の単一フラッシュ点: ここで1回だけ未送信の確定表示候補をコミットする
    // （RESEARCH.mdのAnti-Patterns「フラッシュを複数箇所で重複して行う」に
    // 従い、1キーイベントにつきここ1回だけ）。
    let flushed = ctx.ctx.flush_last_commit();

    if !ctrl && !other && keysym == 0xFF08 {
        if flushed {
            // D-13: 語をコミットしてからBackSpaceをアプリへ転送する
            ctx.forward_key = true;
            return 1;
        }
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    if !ctrl && !other && is_romaji_char(keysym) {
        ctx.ctx.process_key(keysym as u8 as char, false);
        return 1;
    }

    // それ以外（Ctrl/Alt/Super付きのキーを含む非文字キー）:
    // ローマ字のまま確定してキーも転送する（D-03）
    if ctx.ctx.commit_raw_romaji() {
        ctx.forward_key = true;
        return 1;
    }
    // 不変条件（flushedが真ならローマ字バッファは空）により、上のcommit_raw_romajiと
    // この分岐が同時に成立することはない
    if flushed {
        ctx.forward_key = true;
        return 1;
    }
    0
}

// ---------------------------------------------------------------------------
// 不透明ポインタ型
// ---------------------------------------------------------------------------

/// FFI用の入力コンテキスト（不透明ポインタ）
///
/// C側からはポインタとしてのみ扱われる。
/// 内部に `SekkaContext` を保持する。
pub struct SekkaContextFfi {
    ctx: SekkaContext,
    /// 直前のキーイベントの生のキーをアプリへ転送すべきかのフラグ（D-03）。
    /// `sekka_context_take_forward_key`で取り出すとfalseに戻る。
    forward_key: bool,
}

/// FFI用の辞書ハンドル（不透明ポインタ）
///
/// C側からはポインタとしてのみ扱われる。
/// 内部に `Arc<dyn Dictionary>` を保持し、複数のコンテキストで共有できる。
pub struct SekkaDictionaryFfi {
    dict: Arc<dyn Dictionary>,
}

// ---------------------------------------------------------------------------
// バージョン文字列
// ---------------------------------------------------------------------------

/// ライブラリのバージョン文字列（NUL終端）
static VERSION: &str = concat!(env!("CARGO_PKG_VERSION"), "\0");

// ---------------------------------------------------------------------------
// T026a: コンテキスト管理
// ---------------------------------------------------------------------------

/// 新しい入力コンテキストを生成する
///
/// 呼び出し元は使用後に `sekka_context_free` で解放する責務を持つ。
/// 生成に失敗した場合（パニック発生時）はNULLを返す。
#[no_mangle]
pub extern "C" fn sekka_context_new() -> *mut SekkaContextFfi {
    catch_unwind(|| {
        let ffi = Box::new(SekkaContextFfi {
            ctx: SekkaContext::new(),
            forward_key: false,
        });
        Box::into_raw(ffi)
    })
    .unwrap_or(ptr::null_mut())
}

/// 入力コンテキストを解放する
///
/// NULLポインタを渡した場合は何もしない。
/// 同一ポインタに対して複数回呼び出してはならない（未定義動作）。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
/// 呼び出し後 `ctx` は無効になる。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_free(ctx: *mut SekkaContextFfi) {
    if ctx.is_null() {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
        drop(Box::from_raw(ctx));
    }));
}

/// 入力コンテキストの状態をリセットする
///
/// プリエディット・出力キュー・ローマ字バッファをクリアする。
/// 辞書リストはリセットされない。
/// NULLポインタを渡した場合は何もしない。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_reset(ctx: *mut SekkaContextFfi) {
    if ctx.is_null() {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        ctx.ctx.reset();
    }));
}

/// C側で確保された文字列を解放する
///
/// `sekka_context_get_preedit` や `sekka_context_poll_output` 等が返した
/// 文字列ポインタを解放するために使用する。
/// NULLポインタを渡した場合は何もしない。
///
/// # Safety
/// `str_ptr` はNULLか、本ライブラリが返した未解放の文字列でなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_free_string(str_ptr: *mut c_char) {
    if str_ptr.is_null() {
        return;
    }
    let _ = catch_unwind(|| unsafe {
        drop(CString::from_raw(str_ptr));
    });
}

/// ライブラリのバージョン文字列を返す
///
/// 返されるポインタは静的領域を指しており、解放してはならない。
#[no_mangle]
pub extern "C" fn sekka_get_version() -> *const c_char {
    VERSION.as_ptr() as *const c_char
}

// ---------------------------------------------------------------------------
// T026b: キーイベント・プリエディット
// ---------------------------------------------------------------------------

/// キーイベントを処理する
///
/// # 引数
/// * `ctx` - 入力コンテキストのポインタ
/// * `keysym` - X11キーシンボル値
/// * `modifiers` - 修飾キーのビットマスク
/// * `is_release` - キーリリースの場合は非ゼロ
///
/// # 戻り値
/// イベントを消費した場合は1、無視した場合は0を返す。
/// NULLポインタやパニック時は0を返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_process_key_event(
    ctx: *mut SekkaContextFfi,
    keysym: u32,
    modifiers: u32,
    is_release: c_int,
) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        let release = is_release != 0;
        // キーリリースは無視する
        if release {
            return 0;
        }

        // このイベントの転送フラグを初期化する（前のイベントの値を持ち越さない）
        ctx.forward_key = false;

        // 修飾キー単独の押下は未消費とし、状態・バッファ・直前確定を変えない
        // （Shiftを押しながら大文字を打つ、Ctrlを押してからJを押す、等のため）
        if is_modifier_keysym(keysym) {
            return 0;
        }

        use crate::context::ConversionState;
        if ctx.ctx.state() == ConversionState::Selecting {
            if handle_selecting_key(ctx, keysym, modifiers) {
                return 1;
            }
            // その他のキー（D-09）: 選択中の候補で確定してから、同じキーを
            // Input状態（バッファ空）として再処理する。文字キーなら新しい
            // ローマ字入力になり、非文字キーなら転送される。
            ctx.ctx.confirm();
            let result = dispatch_input(ctx, keysym, modifiers);
            if result == 0 {
                ctx.forward_key = true;
                return 1;
            }
            return result;
        }

        dispatch_input(ctx, keysym, modifiers)
    }))
    .unwrap_or(0)
}

/// 直前のキーイベントの生のキーをアプリへ転送すべきかを取り出す（D-03）
///
/// 呼び出し側（fcitx5-sekka）は確定出力とプリエディット更新の後に、
/// これが1を返したときだけそのキーイベントの生のキーをアプリへ転送する。
/// 取り出すと内部値は0に戻る。NULLポインタやパニック時は0を返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_take_forward_key(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        if ctx.forward_key {
            ctx.forward_key = false;
            1
        } else {
            0
        }
    }))
    .unwrap_or(0)
}

/// プリエディット文字列を取得する
///
/// 呼び出し元は返されたポインタを `sekka_free_string` で解放する責務を持つ。
/// NULLポインタやパニック時はNULLを返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_preedit(ctx: *mut SekkaContextFfi) -> *mut c_char {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        let preedit = ctx.ctx.get_preedit().to_string();
        match CString::new(preedit) {
            Ok(cstr) => cstr.into_raw(),
            Err(_) => ptr::null_mut(),
        }
    }))
    .unwrap_or(ptr::null_mut())
}

/// プリエディットのカーソル位置を取得する
///
/// バイト単位のカーソル位置を返す。
/// NULLポインタやパニック時は0を返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_preedit_cursor_pos(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        ctx.ctx.get_preedit().len() as c_int
    }))
    .unwrap_or(0)
}

/// 確定済み出力文字列をポーリングする
///
/// 出力キューから確定済みの文字列を一つ取り出す。
/// キューが空の場合はNULLを返す。
/// 呼び出し元は返されたポインタを `sekka_free_string` で解放する責務を持つ。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_poll_output(ctx: *mut SekkaContextFfi) -> *mut c_char {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        match ctx.ctx.poll_output() {
            Some(output) => match CString::new(output) {
                Ok(cstr) => cstr.into_raw(),
                Err(_) => ptr::null_mut(),
            },
            None => ptr::null_mut(),
        }
    }))
    .unwrap_or(ptr::null_mut())
}

// ---------------------------------------------------------------------------
// T026c: 辞書管理
// ---------------------------------------------------------------------------

// --- 辞書エラーコード（D-64） ---
//
// `fcitx5-sekka/src/sekka.h` の手書き enum と同じ数値を持つ。片方だけ変えると
// 古いシグネチャのままコンパイルが通ってしまうため、値を変更する場合は両方を
// 手で同期すること（02.1-RESEARCH.md Pitfall 1）。

/// 成功
pub const SEKKA_DICT_OK: c_int = 0;
/// 引数が不正（NULLパス・非UTF-8パスなど）
pub const SEKKA_DICT_ERROR_INVALID_ARG: c_int = 1;
/// 辞書ファイルが見つからない（`DictError::NotFound`）
pub const SEKKA_DICT_ERROR_NOT_FOUND: c_int = 2;
/// 辞書ファイルを開けない（権限等、`DictError::IoError`）
pub const SEKKA_DICT_ERROR_UNREADABLE: c_int = 3;
/// 辞書ファイルの内容が壊れている（`DictError::CorruptFormat`）
pub const SEKKA_DICT_ERROR_CORRUPT: c_int = 4;
/// 上記以外のエラー
pub const SEKKA_DICT_ERROR_OTHER: c_int = 5;

/// `DictError` をC ABI向けの整数コードへ写す唯一の変換点。
///
/// この対応表を`capi.rs`の外に散らさない（C++側は数値を解釈するだけにする）。
fn dict_error_code(e: &DictError) -> c_int {
    match e {
        DictError::NotFound(_) => SEKKA_DICT_ERROR_NOT_FOUND,
        DictError::IoError(_) => SEKKA_DICT_ERROR_UNREADABLE,
        DictError::CorruptFormat(_) => SEKKA_DICT_ERROR_CORRUPT,
        DictError::BackendError(_)
        | DictError::SerializationError(_)
        | DictError::ReadOnlyViolation => SEKKA_DICT_ERROR_OTHER,
    }
}

/// ファイル辞書（読み取り専用）を開き、失敗時にエラー種別を受け取る
///
/// 不変フォーマット（`ImmutableFileDict`）のマスター辞書を指定パスで開く。
/// 辞書ロード失敗の3種別（存在しない／開けない／壊れている）を`out_error`へ
/// 書き込む（D-64、SC6の検知側）。
///
/// # 引数
/// * `path` - 辞書ファイルのパス（NUL終端UTF-8文字列）
/// * `encoding` - エンコーディング指定（現在は無視される。将来の拡張用）
/// * `out_error` - エラー種別の書き込み先。NULLなら何も書かない
///
/// # 戻り値
/// 辞書ハンドル。失敗時はNULLを返す。
/// 呼び出し元は `sekka_free_dictionary` で解放する責務を持つ。
///
/// # Safety
/// `path` はNULLか、有効なNUL終端文字列を指していなければならない。
/// `out_error` はNULLか、書き込み可能な`c_int`を指していなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_file_dict_new_with_error(
    path: *const c_char,
    _encoding: *const c_char,
    out_error: *mut c_int,
) -> *mut SekkaDictionaryFfi {
    // クロージャの外（catch_unwindの外）で書くと、途中でreturnするあらゆる
    // 失敗経路（NULLチェック・非UTF-8・パニック）でも確実に一箇所で書ける。
    let write_error = |code: c_int| {
        if !out_error.is_null() {
            unsafe {
                *out_error = code;
            }
        }
    };
    if path.is_null() {
        write_error(SEKKA_DICT_ERROR_INVALID_ARG);
        return ptr::null_mut();
    }
    let result = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let path_str = unsafe { CStr::from_ptr(path) };
        let path_str = match path_str.to_str() {
            Ok(s) => s,
            Err(_) => return Err(SEKKA_DICT_ERROR_INVALID_ARG),
        };
        match ImmutableFileDict::open(path_str) {
            Ok(dict) => {
                let ffi = Box::new(SekkaDictionaryFfi {
                    dict: Arc::new(dict),
                });
                Ok(Box::into_raw(ffi))
            }
            Err(e) => Err(dict_error_code(&e)),
        }
    }));
    match result {
        Ok(Ok(ptr)) => {
            write_error(SEKKA_DICT_OK);
            ptr
        }
        Ok(Err(code)) => {
            write_error(code);
            ptr::null_mut()
        }
        Err(_) => {
            // パニックで`unwrap_or`相当に落ちたときも`out_error`を明示する
            write_error(SEKKA_DICT_ERROR_OTHER);
            ptr::null_mut()
        }
    }
}

/// ファイル辞書（読み取り専用）を開く
///
/// 不変フォーマット（`ImmutableFileDict`）のマスター辞書を指定パスで開く。
/// エラー種別が必要な場合は `sekka_file_dict_new_with_error` を使う。
///
/// # 引数
/// * `path` - 辞書ファイルのパス（NUL終端UTF-8文字列）
/// * `encoding` - エンコーディング指定（現在は無視される。将来の拡張用）
///
/// # 戻り値
/// 辞書ハンドル。失敗時はNULLを返す。
/// 呼び出し元は `sekka_free_dictionary` で解放する責務を持つ。
///
/// # Safety
/// `path` はNULLか、有効なNUL終端文字列を指していなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_file_dict_new(
    path: *const c_char,
    encoding: *const c_char,
) -> *mut SekkaDictionaryFfi {
    unsafe { sekka_file_dict_new_with_error(path, encoding, ptr::null_mut()) }
}

/// ユーザー辞書（読み書き可能）を開く
///
/// sledバックエンドのユーザー辞書を指定パスで開く。
/// パスが存在しない場合は新規作成される。
///
/// # 引数
/// * `path` - 辞書ファイルのパス（NUL終端UTF-8文字列）
/// * `encoding` - エンコーディング指定（現在は無視される。将来の拡張用）
///
/// # 戻り値
/// 辞書ハンドル。失敗時はNULLを返す。
/// 呼び出し元は `sekka_free_dictionary` で解放する責務を持つ。
///
/// # Safety
/// `path` はNULLか、有効なNUL終端文字列を指していなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_user_dict_new(
    path: *const c_char,
    _encoding: *const c_char,
) -> *mut SekkaDictionaryFfi {
    if path.is_null() {
        return ptr::null_mut();
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let path_str = unsafe { CStr::from_ptr(path) };
        let path_str = match path_str.to_str() {
            Ok(s) => s,
            Err(_) => return ptr::null_mut(),
        };
        match UserDict::open(path_str) {
            Ok(dict) => {
                let ffi = Box::new(SekkaDictionaryFfi {
                    dict: Arc::new(dict),
                });
                Box::into_raw(ffi)
            }
            Err(_) => ptr::null_mut(),
        }
    }))
    .unwrap_or(ptr::null_mut())
}

/// 辞書ハンドルを解放する
///
/// NULLポインタを渡した場合は何もしない。
/// 同一ポインタに対して複数回呼び出してはならない（未定義動作）。
///
/// # Safety
/// `dict` はNULLか、`sekka_file_dict_new` / `sekka_user_dict_new` が返した未解放のポインタでなければならない。
/// 呼び出し後 `dict` は無効になる。
#[no_mangle]
pub unsafe extern "C" fn sekka_free_dictionary(dict: *mut SekkaDictionaryFfi) {
    if dict.is_null() {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
        drop(Box::from_raw(dict));
    }));
}

/// 辞書ハンドル単体をディスクに保存する（D-102）
///
/// `sekka_context_save_dictionaries`は`SekkaContextFfi*`（＝入力コンテキスト）
/// を要求するため、fcitx5の`AddonInstance::save()`が呼ばれた瞬間に入力
/// コンテキストが1つも存在しない場合、辿る先が無く何も保存されない
/// （RESEARCH Assumptions Log A1）。`SekkaEngine`は辞書ハンドル（`userDict_`）
/// を常に自分で保持しているため、辞書ハンドル単位のこのAPIがあれば
/// 入力コンテキストの有無に関わらず保存できる。読み取り専用辞書ハンドルに
/// 対しても`Dictionary::save()`の既定実装（`Ok(())`）により安全に0を返す。
/// 両者を残すのは、`sekka_context_save_dictionaries`がC ABI契約書
/// （`libsekka-capi.md:242-243`）が既に約束している公開APIであり、D-102が
/// その契約を生かすと決めているため。Rust側のパニックは`catch_unwind`で
/// 捕捉し、C++側へ伝播させず非0に落とす。
///
/// # Safety
/// `dict` はNULLか、`sekka_file_dict_new` / `sekka_user_dict_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_dictionary_save(dict: *mut SekkaDictionaryFfi) -> c_int {
    if dict.is_null() {
        return 1;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let dict = unsafe { &*dict };
        match dict.dict.save() {
            Ok(()) => 0,
            Err(_) => 1,
        }
    }))
    .unwrap_or(1)
}

/// コンテキストに辞書リストを設定する
///
/// 以前設定されていた辞書リストは置き換えられる。
/// 辞書はコンテキストと共有されるため、同じ辞書ハンドルを複数の
/// コンテキストに設定できる。`count` が0の場合は辞書リストを空にする。
///
/// # 引数
/// * `ctx` - 入力コンテキストのポインタ
/// * `dicts` - 辞書ハンドルのポインタ配列（`count` が0ならNULL可）
/// * `count` - 配列の要素数
///
/// # 注意
/// 辞書ハンドルの所有権は呼び出し元に残る。呼び出し元は不要になった時点で
/// `sekka_free_dictionary` で解放する。解放後もコンテキストは辞書を参照し続け、
/// 辞書本体は最後の参照が消えた時点で閉じられる。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
/// `dicts` はNULLか、`count` 個の要素を持つ配列を指していなければならない。
/// 各要素はNULLか、未解放の辞書ハンドルでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_set_dictionaries(
    ctx: *mut SekkaContextFfi,
    dicts: *mut *mut SekkaDictionaryFfi,
    count: c_int,
) {
    if ctx.is_null() || count < 0 || (dicts.is_null() && count > 0) {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        let dict_ptrs: &[*mut SekkaDictionaryFfi] = if count == 0 {
            &[]
        } else {
            unsafe { slice::from_raw_parts(dicts, count as usize) }
        };

        let dict_list = dict_ptrs
            .iter()
            .filter(|p| !p.is_null())
            .map(|&p| Arc::clone(unsafe { &(*p).dict }))
            .collect();

        ctx.ctx.reset();
        ctx.ctx.set_dictionaries(dict_list);
    }));
}

// ---------------------------------------------------------------------------
// 候補リスト操作（US2）
// ---------------------------------------------------------------------------

/// 現在の候補数を返す
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_candidate_count(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        ctx.ctx.get_candidates().len() as c_int
    }))
    .unwrap_or(0)
}

/// 候補リストを取得する
///
/// # 戻り値
/// `candidates` に書き込んだスロット数。NUL バイトを含む候補（`CString::new`
/// が失敗する）のスロットには NULL が書かれるが、その分も数に含む
/// （folded todo / 01.2-REVIEW WR-01 → 01.4-REVIEW WR-01）。呼び出し側は
/// この数をそのまま `sekka_free_candidate_list` に渡すこと。`sekka_context_get_candidate_count`
/// （候補の総数、`offset`/`max_count` を考慮しない）とは意味が異なる。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
/// `candidates` はNULLか、`max_count` 個以上の書き込み可能な要素を持つ配列を指していなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_candidates(
    ctx: *mut SekkaContextFfi,
    candidates: *mut *mut c_char,
    max_count: c_int,
    offset: c_int,
) -> c_int {
    if ctx.is_null() || candidates.is_null() || max_count <= 0 || offset < 0 {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        let cands = ctx.ctx.get_candidates();
        let offset = offset as usize;
        let max_count = max_count as usize;
        let out = unsafe { slice::from_raw_parts_mut(candidates, max_count) };
        let mut count = 0;
        for i in 0..max_count {
            if offset + i >= cands.len() {
                break;
            }
            if let Ok(cstr) = CString::new(cands[offset + i].display.clone()) {
                out[i] = cstr.into_raw();
                count += 1;
            } else {
                // NULバイトを含む候補はNULLを書くが、書き込んだスロットである
                // ことに変わりはないためcountに含める（sekka_free_candidate_list
                // の走査範囲と一致させる。折り込みtodo / SC7）。
                out[i] = ptr::null_mut();
                count += 1;
            }
        }
        count as c_int
    }))
    .unwrap_or(0)
}

/// 指定インデックスの候補を選択する
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_select_candidate(ctx: *mut SekkaContextFfi, index: c_int) {
    if ctx.is_null() || index < 0 {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        // `next_candidate` / `prev_candidate` は `state != Selecting` なら何もせず
        // return する。したがって「候補が非空」かつ「state != Selecting」のまま
        // 下のループに入ると `candidate_index` が永久に動かず、fcitx5全体が
        // フリーズする（01.2-REVIEW WR-02）。この不変条件をコードに書いておかないと、
        // 将来C++側が候補ウィンドウのクリック選択でこの関数を呼び始めた瞬間に踏む。
        if ctx.ctx.state() != ConversionState::Selecting {
            return;
        }
        let count = ctx.ctx.get_candidates().len() as i32;
        if index >= count {
            return;
        }
        // 二重の歯止め。`next_candidate` / `prev_candidate` は末尾・先頭で
        // ラップアラウンドするので、任意の目標indexへは高々`count`回で到達する。
        // 上のガードが将来崩れても、ここでループは必ず終わる。
        let mut steps_left = count;
        while ctx.ctx.get_candidate_index() != index && steps_left > 0 {
            if ctx.ctx.get_candidate_index() < index {
                ctx.ctx.next_candidate();
            } else {
                ctx.ctx.prev_candidate();
            }
            steps_left -= 1;
        }
    }));
}

/// 選択中の候補、または確定表示状態のプリエディット上の候補を、その場でコミットする（D-15）
///
/// Selecting状態なら選択中の候補を確定表示状態へ移してからコミットし、
/// 確定表示状態ならそのままコミットする（`finalize_staged`へ委譲）。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_confirm_candidate(ctx: *mut SekkaContextFfi) {
    if ctx.is_null() {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        ctx.ctx.finalize_staged();
    }));
}

/// 選択中の候補インデックスを取得する
///
/// 選択なし・NULLポインタ・パニック時は-1を返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_candidate_index(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return -1;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        ctx.ctx.get_candidate_index()
    }))
    .unwrap_or(-1)
}

/// 候補リストのメモリを解放する
///
/// `count` は `sekka_context_get_candidates` の戻り値をそのまま渡すこと。NULL
/// スロットは読み飛ばす（NULバイトを含む候補で書かれたNULLも安全にスキップ
/// される。折り込みtodo / SC7）。
///
/// # Safety
/// `candidates` はNULLか、`sekka_context_get_candidates` が書き込んだ `count` 個の要素を持つ配列を指していなければならない。
/// 各要素はNULLか、未解放の文字列でなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_free_candidate_list(candidates: *mut *mut c_char, count: c_int) {
    if candidates.is_null() || count <= 0 {
        return;
    }
    let _ = catch_unwind(|| {
        let ptrs = unsafe { slice::from_raw_parts(candidates, count as usize) };
        for &p in ptrs {
            if !p.is_null() {
                unsafe {
                    drop(CString::from_raw(p));
                }
            }
        }
    });
}

/// コンテキストが参照する全辞書をディスクに保存する（D-102）
///
/// `SekkaContext::save_dictionaries()`（`Task 1`で新設）を呼び、実際の
/// 成否を返す。C ABI契約（`libsekka-capi.md:242-243`）どおり0=成功、
/// 非0=エラー。`ctx`がNULLのとき、または保存に失敗する辞書が含まれる
/// ときは非0を返す。辞書が1つも設定されていないコンテキストに対しては
/// 保存すべきものが無いので0を返す（no-op成功）。Rust側のパニックは
/// `catch_unwind`で捕捉し、C++側へ伝播させず非0に落とす。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_save_dictionaries(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 1;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        match ctx.ctx.save_dictionaries() {
            Ok(()) => 0,
            Err(_) => 1,
        }
    }))
    .unwrap_or(1)
}

// ---------------------------------------------------------------------------
// 設定API（US3）
// ---------------------------------------------------------------------------

/// 変換トリガーが押されたことを通知する（D-110）
///
/// トリガーは状態によって3通りの意味を持つ:
/// - 初期状態でローマ字バッファが非空: 変換を開始する
/// - 確定表示状態（直前に確定した語がある）: 選び直しを開始する
/// - 選び直し中: 次候補へ進む
///
/// この3分岐は`SekkaContext::process_key(ch, is_ctrl_j=true)`
/// （`libsekka/src/context.rs`）に既に実装されている。この関数はC++側が
/// 持つ「トリガーキーが押された」という1ビットの情報を`is_ctrl_j=true`と
/// してそこへ委譲するだけで、状態遷移の分岐そのものはlibsekka内部に閉じる。
/// 本家 kiyoka/sekka が変数`sekka-rK-trans-key`を`sekka-mode-map`と
/// `sekka-select-mode-map`の両方に束縛している構造と同型（D-109）。
/// キーがトリガーかどうかの判定（`Key::checkKeyList`によるKeyList照合）は
/// C++側（`fcitx5-sekka/src/sekka.cpp`）の責務であり、この関数は「トリガーが
/// 押された」以上の情報を受け取らない（`sekka_context_process_key_event`の
/// シグネチャは変えない、D-110）。
///
/// # 戻り値
/// イベントを消費した場合は1、無視した場合は0を返す。NULLポインタや
/// パニック時は0を返す。
///
/// # Safety
/// `ctx` はNULLか、`sekka_context_new` が返した未解放のポインタでなければならない。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_trigger(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        // このイベントの転送フラグを初期化する（前のイベントの値を持ち越さない。
        // `sekka_context_process_key_event`と同じ規律。ここで初期化しないと、
        // 前のキーイベントの転送フラグが生き残り、トリガー押下で生キーが
        // アプリへ二重に届く）
        ctx.forward_key = false;
        if ctx.ctx.process_key('\0', true) {
            1
        } else {
            0
        }
    }))
    .unwrap_or(0)
}

// ---------------------------------------------------------------------------
// テスト
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dictionary::dict_format;
    use crate::dictionary::DictEntry;
    use std::collections::BTreeMap;
    use std::ffi::CStr;

    #[test]
    fn コンテキストの生成と解放() {
        unsafe {
            let ctx = sekka_context_new();
            assert!(!ctx.is_null());
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn nullポインタの解放は安全() {
        unsafe {
            sekka_context_free(ptr::null_mut());
            sekka_free_string(ptr::null_mut());
            sekka_free_dictionary(ptr::null_mut());
        }
    }

    #[test]
    fn nullコンテキストへの操作は安全() {
        unsafe {
            sekka_context_reset(ptr::null_mut());
            assert_eq!(sekka_context_process_key_event(ptr::null_mut(), 0, 0, 0), 0);
            assert!(sekka_context_get_preedit(ptr::null_mut()).is_null());
            assert_eq!(sekka_context_get_preedit_cursor_pos(ptr::null_mut()), 0);
            assert!(sekka_context_poll_output(ptr::null_mut()).is_null());
            assert_eq!(sekka_context_get_candidate_index(ptr::null_mut()), -1);
            assert_eq!(sekka_context_take_forward_key(ptr::null_mut()), 0);
        }
    }

    #[test]
    fn バージョン文字列を取得できる() {
        unsafe {
            let ver = sekka_get_version();
            assert!(!ver.is_null());
            let ver_str = CStr::from_ptr(ver);
            let ver_str = ver_str.to_str().expect("バージョン文字列のUTF-8変換に失敗");
            assert!(!ver_str.is_empty());
            // Cargo.tomlのバージョンと一致することを確認
            assert_eq!(ver_str, env!("CARGO_PKG_VERSION"));
        }
    }

    #[test]
    fn キー入力でプリエディットが更新される() {
        unsafe {
            let ctx = sekka_context_new();
            assert!(!ctx.is_null());

            // 'a' を入力 → プリエディットにローマ字"a"が表示される
            let consumed = sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "a");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn リリースイベントは無視される() {
        unsafe {
            let ctx = sekka_context_new();
            let consumed = sekka_context_process_key_event(ctx, b'a' as u32, 0, 1);
            assert_eq!(consumed, 0);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 入力中のエンターはローマ字のまま確定して転送する() {
        unsafe {
            let ctx = sekka_context_new();

            // "ls" を入力（ローマ字がバッファに蓄積される）
            sekka_context_process_key_event(ctx, b'l' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b's' as u32, 0, 0);

            // Enterはローマ字のまま確定し、キーも転送される（D-03）
            let consumed = sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
            assert_eq!(consumed, 1);

            // プリエディットは空になる
            let preedit = sekka_context_get_preedit(ctx);
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "");
            sekka_free_string(preedit);

            // 出力をポーリング（ローマ字のまま"ls"）
            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            let output_str = CStr::from_ptr(output);
            assert_eq!(output_str.to_str().unwrap(), "ls");
            sekka_free_string(output);

            // キューが空になっていることを確認
            let output2 = sekka_context_poll_output(ctx);
            assert!(output2.is_null());

            // 同じキー（Enter）が転送される
            assert_eq!(sekka_context_take_forward_key(ctx), 1);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 入力中の非文字キーはローマ字のまま確定して転送する() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'h' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'i' as u32, 0, 0);

            let consumed = sekka_context_process_key_event(ctx, 0x20, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "hi");
            sekka_free_string(output);

            assert_eq!(sekka_context_take_forward_key(ctx), 1);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 入力中のエスケープはローマ字のまま確定して転送する() {
        unsafe {
            let ctx = sekka_context_new();

            for ch in "abc".bytes() {
                sekka_context_process_key_event(ctx, ch as u32, 0, 0);
            }

            let consumed = sekka_context_process_key_event(ctx, 0xFF1B, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "abc");
            sekka_free_string(output);

            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 大文字小文字を保ったまま確定する() {
        unsafe {
            let ctx = sekka_context_new();

            for ch in "Hello".bytes() {
                sekka_context_process_key_event(ctx, ch as u32, 0, 0);
            }

            let consumed = sekka_context_process_key_event(ctx, 0x20, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "Hello");
            sekka_free_string(output);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 入力中の記号は文字キーとしてローマ字バッファに溜まる() {
        // D-20/D-29: `.`は記号の受け入れ集合に入ったため、非文字キー（即座に
        // ローマ字バッファを確定してアプリへ転送）ではなく文字キー（バッファに
        // 溜まる）として扱われる。期待値は反転前のテストの正反対になる。
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null(), "記号キーではコミットされないはず");
            assert_eq!(sekka_context_take_forward_key(ctx), 0);
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "ka.");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 入力中の数字は文字キーとしてローマ字バッファに溜まる() {
        // D-21/D-29: 数字（0-9）は本家の数字変換分岐（NumberOnly/NumberPrefixed）
        // と同時に受け入れる文字キーになった。期待値は反転前のテストの正反対になる。
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b'1' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null(), "数字キーではコミットされないはず");
            assert_eq!(sekka_context_take_forward_key(ctx), 0);
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "ka1");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn is_romaji_charは数字0から9を受理する() {
        // D-21: is_romaji_char単体でも0x30('0')〜0x39('9')がtrueであることを固定する。
        for keysym in 0x30u32..=0x39 {
            assert!(is_romaji_char(keysym), "keysym={:#x}", keysym);
        }
    }

    #[test]
    fn is_romaji_charはハイフンを文字キーとして受理する() {
        // 02-01: `-`（keysym 0x2D）が文字キーであることをis_romaji_char単体で固定する。
        // spec.md FR-003/FR-014・REQUIREMENTS.md FR-003の文字キー集合に`-`が
        // 明示的に列挙されており、実装（末尾の`|| keysym == b'-' as u32`）も
        // 一致していることを確認済み（02-RESEARCH.md Open Question 1 / Assumptions Log A4）。
        assert!(is_romaji_char(b'-' as u32));
    }

    #[test]
    fn 長音記号はローマ字として溜まる() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'o' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b'-' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "ko-");
            sekka_free_string(preedit);

            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn バッファが空の非文字キーは消費しない() {
        unsafe {
            let ctx = sekka_context_new();

            let consumed = sekka_context_process_key_event(ctx, 0x20, 0, 0);
            assert_eq!(consumed, 0);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 修飾キー単独ではローマ字を確定しない() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);

            for keysym in [0xFFE1u32, 0xFFE3, 0xFFE9, 0xFFEB, 0xFE03] {
                let consumed = sekka_context_process_key_event(ctx, keysym, 0, 0);
                assert_eq!(consumed, 0);
                let preedit = sekka_context_get_preedit(ctx);
                assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "k");
                sekka_free_string(preedit);
            }

            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 修飾キー単独では確定表示状態が無効にならない() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            sekka_context_trigger(ctx);
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            let consumed = sekka_context_process_key_event(ctx, 0xFFE3, 0, 0);
            assert_eq!(consumed, 0);

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            // 選び直しの入口ではコミットも削除要求も発生しない（D-18第1段）
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の他のキーはコミットして転送する() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            sekka_context_trigger(ctx);
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            // 確定表示状態ではCtrl-J以外のすべてのキーがコミットして転送される（D-12）
            let consumed = sekka_context_process_key_event(ctx, 0xFF53, 0, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);
            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            // コミット済みなので、続くCtrl-Jは選び直しに入る対象がなく未消費
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn バックスペースでローマ字を1文字消す() {
        unsafe {
            let ctx = sekka_context_new();
            for ch in "kan".bytes() {
                sekka_context_process_key_event(ctx, ch as u32, 0, 0);
            }

            let consumed = sekka_context_process_key_event(ctx, 0xFF08, 0, 0);
            assert_eq!(consumed, 1);
            let preedit = sekka_context_get_preedit(ctx);
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "ka");
            sekka_free_string(preedit);

            sekka_context_process_key_event(ctx, 0xFF08, 0, 0);
            sekka_context_process_key_event(ctx, 0xFF08, 0, 0);
            let preedit = sekka_context_get_preedit(ctx);
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "");
            sekka_free_string(preedit);

            let consumed = sekka_context_process_key_event(ctx, 0xFF08, 0, 0);
            assert_eq!(consumed, 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn alt付きやsuper付きのキーは非文字キー() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b'f' as u32, 0x8, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "k");
            sekka_free_string(output);
            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b'f' as u32, 0x40, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "k");
            sekka_free_string(output);
            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn ctrl付きの他のキーは非文字キー() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            let consumed = sekka_context_process_key_event(ctx, b's' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "k");
            sekka_free_string(output);
            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn リセットでプリエディットがクリアされる() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);

            sekka_context_reset(ctx);

            let preedit = sekka_context_get_preedit(ctx);
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "");
            sekka_free_string(preedit);

            assert_eq!(sekka_context_get_preedit_cursor_pos(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn カーソル位置が正しく返される() {
        unsafe {
            let ctx = sekka_context_new();

            // 'k' を入力（ローマ字バッファに蓄積）
            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            let pos = sekka_context_get_preedit_cursor_pos(ctx);
            assert_eq!(pos, 1); // "k" = 1バイト

            // 'a' を入力 → プリエディットは"ka"（ローマ字のまま）
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let pos = sekka_context_get_preedit_cursor_pos(ctx);
            assert_eq!(pos, 2); // "ka" = 2バイト

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn null辞書パスは安全に処理される() {
        unsafe {
            let dict = sekka_file_dict_new(ptr::null(), ptr::null());
            assert!(dict.is_null());

            let dict = sekka_user_dict_new(ptr::null(), ptr::null());
            assert!(dict.is_null());
        }
    }

    // === D-64: sekka_file_dict_new_with_error のエラー種別 ===

    #[test]
    fn 存在しないパスでnot_foundになり何も作られない() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let missing_path = tmp.path().join("does-not-exist.dict");
            let path_cstr =
                CString::new(missing_path.to_str().unwrap()).expect("CString生成に失敗");

            let mut out_error: c_int = SEKKA_DICT_OK;
            let dict =
                sekka_file_dict_new_with_error(path_cstr.as_ptr(), ptr::null(), &mut out_error);

            assert!(dict.is_null());
            assert_eq!(out_error, SEKKA_DICT_ERROR_NOT_FOUND);
            assert!(
                !missing_path.exists(),
                "存在しないパスに空の辞書が作られてはならない（sledの旧挙動が消えたことの証明）"
            );
        }
    }

    #[test]
    fn ヘッダを壊したファイルでcorruptになる() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let path = tmp.path().join("corrupt.dict");
            std::fs::write(&path, [0u8; 64]).expect("書き込みに失敗");
            let path_cstr = CString::new(path.to_str().unwrap()).expect("CString生成に失敗");

            let mut out_error: c_int = SEKKA_DICT_OK;
            let dict =
                sekka_file_dict_new_with_error(path_cstr.as_ptr(), ptr::null(), &mut out_error);

            assert!(dict.is_null());
            assert_eq!(out_error, SEKKA_DICT_ERROR_CORRUPT);
        }
    }

    #[test]
    fn out_errorがnullでも落ちない() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let missing_path = tmp.path().join("does-not-exist.dict");
            let path_cstr =
                CString::new(missing_path.to_str().unwrap()).expect("CString生成に失敗");

            let dict =
                sekka_file_dict_new_with_error(path_cstr.as_ptr(), ptr::null(), ptr::null_mut());
            assert!(dict.is_null());
        }
    }

    #[test]
    fn pathがnullならinvalid_argになる() {
        unsafe {
            let mut out_error: c_int = SEKKA_DICT_OK;
            let dict = sekka_file_dict_new_with_error(ptr::null(), ptr::null(), &mut out_error);

            assert!(dict.is_null());
            assert_eq!(out_error, SEKKA_DICT_ERROR_INVALID_ARG);
        }
    }

    #[test]
    fn ユーザー辞書の生成と解放() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let dict_path = tmp.path().join("test_user_dict");
            let path_cstr = CString::new(dict_path.to_str().unwrap()).expect("CString生成に失敗");

            let dict = sekka_user_dict_new(path_cstr.as_ptr(), ptr::null());
            assert!(!dict.is_null());
            sekka_free_dictionary(dict);
        }
    }

    #[test]
    fn 辞書ハンドルは複数コンテキストで共有できる() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let dict_path = tmp.path().join("shared_user_dict");
            let path_cstr = CString::new(dict_path.to_str().unwrap()).expect("CString生成に失敗");
            let mut dict = sekka_user_dict_new(path_cstr.as_ptr(), ptr::null());
            assert!(!dict.is_null());

            let ctx1 = sekka_context_new();
            let ctx2 = sekka_context_new();
            // 同じハンドルを2つのコンテキストに設定し、再設定もしても二重解放しない
            sekka_context_set_dictionaries(ctx1, &mut dict, 1);
            sekka_context_set_dictionaries(ctx2, &mut dict, 1);
            sekka_context_set_dictionaries(ctx1, &mut dict, 1);

            // ハンドルを解放してもコンテキストは使える
            sekka_free_dictionary(dict);
            assert_eq!(sekka_context_process_key_event(ctx1, b'a' as u32, 0, 0), 1);

            // 辞書リストを空にできる
            sekka_context_set_dictionaries(ctx2, ptr::null_mut(), 0);

            sekka_context_free(ctx1);
            sekka_context_free(ctx2);
        }
    }

    #[test]
    fn 辞書設定のnullコンテキストは安全() {
        unsafe {
            sekka_context_set_dictionaries(ptr::null_mut(), ptr::null_mut(), 0);
        }
    }

    #[test]
    fn 大文字のctrl_jでも変換される() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn ctrl_jで第1候補がプリエディットに置かれコミットされない() {
        unsafe {
            let ctx = sekka_context_new();

            // "a" を入力（ローマ字バッファに蓄積）
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);

            // Ctrl-Jで第1候補がプリエディットに置かれる（候補ウィンドウは出ない、
            // committed_outputも出さない、D-08改）
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            // プリエディットに第1候補が置かれる（ひらがなのみモードなので "あ"）
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "あ");
            sekka_free_string(preedit);

            // まだアプリへは送られない
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の再ctrl_jで選び直しに入り削除要求は発生しない() {
        unsafe {
            let ctx = sekka_context_new();

            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            // Ctrl-Jはプリエディットに置くだけでコミットしない（D-08改）
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            // 確定表示状態の再Ctrl-Jで選び直しに入る
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "か");
            sekka_free_string(preedit);

            // 次候補へ（大文字keysymのCtrl-J、fcitx5はCtrl+英字を大文字に正規化する）
            let consumed = sekka_context_process_key_event(ctx, b'J' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 1);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            let preedit_str = CStr::from_ptr(preedit);
            assert_eq!(preedit_str.to_str().unwrap(), "カ");
            sekka_free_string(preedit);

            // Enterで確定表示状態へ戻るだけで、まだコミットしない（D-08改）
            let consumed = sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
            assert_eq!(consumed, 1);
            assert_eq!(sekka_context_get_candidate_count(ctx), 0);

            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "カ");
            sekka_free_string(preedit);

            // 次のキー（Ctrl-J以外）で初めてコミットされる（D-12）
            let consumed = sekka_context_process_key_event(ctx, b's' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "カ");
            sekka_free_string(output);
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "s");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    /// "K","a" を入力してCtrl-Jで即確定（辞書なしなので"か"）、再Ctrl-Jで選び直しに入る。
    /// 選び直しの候補は か(0)・カ(1)・Ｋａ(2)・Ka(3) の4件。
    unsafe fn 辞書なしのkaで選び直しに入る(ctx: *mut SekkaContextFfi) {
        unsafe {
            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            sekka_context_trigger(ctx);
            let output = sekka_context_poll_output(ctx);
            if !output.is_null() {
                sekka_free_string(output);
            }
            let entered = sekka_context_trigger(ctx);
            assert_eq!(entered, 1);
        }
    }

    /// 選び直し中の候補のプリエディットを取得するヘルパー
    unsafe fn プリエディットを取得(ctx: *mut SekkaContextFfi) -> String {
        unsafe {
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            let preedit_str = CStr::from_ptr(preedit).to_str().unwrap().to_string();
            sekka_free_string(preedit);
            preedit_str
        }
    }

    #[test]
    fn 選び直し中のctrl_lとctrl_eで英字候補に切り替わる() {
        unsafe {
            let ctx = sekka_context_new();
            辞書なしのkaで選び直しに入る(ctx);

            // Ctrl-L（小文字keysym）で半角英字候補へ
            let consumed = sekka_context_process_key_event(ctx, b'l' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "Ka");

            // Ctrl-L（大文字keysym）でも同じ
            let consumed = sekka_context_process_key_event(ctx, b'L' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "Ka");

            // Ctrl-E（小文字keysym）で全角英字候補へ
            let consumed = sekka_context_process_key_event(ctx, b'e' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "Ｋａ");

            // Ctrl-E（大文字keysym）でも同じ
            let consumed = sekka_context_process_key_event(ctx, b'E' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "Ｋａ");

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 選び直し中のctrl_iとctrl_kとctrl_uでかな候補に切り替わる() {
        unsafe {
            let ctx = sekka_context_new();
            辞書なしのkaで選び直しに入る(ctx);

            // Ctrl-I（小文字/大文字）でカタカナ候補へ
            let consumed = sekka_context_process_key_event(ctx, b'i' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "カ");

            let consumed = sekka_context_process_key_event(ctx, b'I' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "カ");

            // Ctrl-K（小文字/大文字）でも同じくカタカナ候補へ
            let consumed = sekka_context_process_key_event(ctx, b'k' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "カ");

            let consumed = sekka_context_process_key_event(ctx, b'K' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "カ");

            // Ctrl-U（小文字/大文字）でひらがな候補へ
            let consumed = sekka_context_process_key_event(ctx, b'u' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "か");

            let consumed = sekka_context_process_key_event(ctx, b'U' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(プリエディットを取得(ctx), "か");

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 漢字候補がなければctrl_aは消費して選択を変えない() {
        unsafe {
            let ctx = sekka_context_new();
            辞書なしのkaで選び直しに入る(ctx);

            // 選び直し直後の選択はindex 0（か）
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);

            // 辞書なしなのでKanji/KanjiWithOkuriの候補が存在しない。
            // キーは消費するが選択は変えない（小文字/大文字とも）。
            let consumed = sekka_context_process_key_event(ctx, b'a' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);

            let consumed = sekka_context_process_key_event(ctx, b'A' as u32, 0x4, 0);
            assert_eq!(consumed, 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    // === 選び直し中の残りのキー割り当て（D-09） ===

    #[test]
    fn 選択モードの次候補キー() {
        unsafe {
            for (keysym, modifiers) in [
                (b'n' as u32, 0x4u32),
                (b'N' as u32, 0x4u32),
                (0x20u32, 0u32),
                (b'j' as u32, 0x4u32),
                (b'J' as u32, 0x4u32),
            ] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                assert_eq!(sekka_context_get_candidate_index(ctx), 0);

                let consumed = sekka_context_process_key_event(ctx, keysym, modifiers, 0);
                assert_eq!(consumed, 1);
                assert_eq!(sekka_context_get_candidate_index(ctx), 1);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードの前候補キー() {
        unsafe {
            for (keysym, modifiers) in [(b'p' as u32, 0x4u32), (b'P' as u32, 0x4u32)] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                let count = sekka_context_get_candidate_count(ctx);

                let consumed = sekka_context_process_key_event(ctx, keysym, modifiers, 0);
                assert_eq!(consumed, 1);
                assert_eq!(sekka_context_get_candidate_index(ctx), count - 1);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードの確定キー() {
        unsafe {
            for (keysym, modifiers) in [
                (0xFF0Du32, 0u32),
                (0xFF8Du32, 0u32),
                (b'm' as u32, 0x4u32),
                (b'M' as u32, 0x4u32),
            ] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                // 次候補へ進めてから確定する（か→カ）
                sekka_context_process_key_event(ctx, b'j' as u32, 0x4, 0);

                let consumed = sekka_context_process_key_event(ctx, keysym, modifiers, 0);
                assert_eq!(consumed, 1);

                // 確定表示状態へ戻るだけで、まだコミットしない（D-08改）
                let output = sekka_context_poll_output(ctx);
                assert!(output.is_null());
                let preedit = sekka_context_get_preedit(ctx);
                assert!(!preedit.is_null());
                assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "カ");
                sekka_free_string(preedit);

                assert_eq!(sekka_context_take_forward_key(ctx), 0);
                assert_eq!(sekka_context_get_candidate_count(ctx), 0);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードの取消キー() {
        unsafe {
            for (keysym, modifiers) in [
                (b'g' as u32, 0x4u32),
                (b'G' as u32, 0x4u32),
                (0x71u32, 0u32),
                (0xFF1Bu32, 0u32),
            ] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                // 次候補へ進めてから取消しても元の確定語（か）のプリエディットに戻る
                sekka_context_process_key_event(ctx, b'j' as u32, 0x4, 0);

                let consumed = sekka_context_process_key_event(ctx, keysym, modifiers, 0);
                assert_eq!(consumed, 1);

                // 取消はコミットしない（D-19で意味変更）
                let output = sekka_context_poll_output(ctx);
                assert!(output.is_null());
                let preedit = sekka_context_get_preedit(ctx);
                assert!(!preedit.is_null());
                assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "か");
                sekka_free_string(preedit);

                assert_eq!(sekka_context_take_forward_key(ctx), 0);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードの大文字qはその他のキー() {
        unsafe {
            let ctx = sekka_context_new();
            辞書なしのkaで選び直しに入る(ctx);

            // 大文字Qは取消キーではなく「その他のキー」: 選択中の候補(か)で
            // 確定してから、同じキーが新しいローマ字入力として続く
            let consumed = sekka_context_process_key_event(ctx, b'Q' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "Q");
            sekka_free_string(preedit);

            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 選択モードのその他の文字キーは確定して入力を続ける() {
        // D-21: 'k'（英字）に加えて'1'（数字）も文字キーとして同じ経路（confirm
        // してから同じキーをdispatch_inputへ再ディスパッチ）を通ることを確認する。
        unsafe {
            for (keysym, expected_preedit) in [(b'k' as u32, "k"), (b'1' as u32, "1")] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                // 次候補へ進めてから文字キーを押す（カで確定し、新しい入力が始まる）
                sekka_context_process_key_event(ctx, b'j' as u32, 0x4, 0);

                let consumed = sekka_context_process_key_event(ctx, keysym, 0, 0);
                assert_eq!(consumed, 1, "keysym={:#x}", keysym);

                let output = sekka_context_poll_output(ctx);
                assert!(!output.is_null(), "keysym={:#x}", keysym);
                assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "カ");
                sekka_free_string(output);

                let preedit = sekka_context_get_preedit(ctx);
                assert!(!preedit.is_null(), "keysym={:#x}", keysym);
                assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), expected_preedit);
                sekka_free_string(preedit);

                assert_eq!(
                    sekka_context_take_forward_key(ctx),
                    0,
                    "keysym={:#x}",
                    keysym
                );

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードのその他の非文字キーは確定して転送する() {
        // D-21: '1'（数字）はD-20/D-21で文字キーになったため、このリストからは
        // 除いた（上の「選択モードのその他の文字キーは確定して入力を続ける」が
        // 数字を含む文字キーの経路をカバーする）。
        unsafe {
            for keysym in [0xFF53u32, 0xFF09, 0xFF08] {
                let ctx = sekka_context_new();
                辞書なしのkaで選び直しに入る(ctx);
                // 次候補へ進めてから非文字キーを押す（カで確定し転送される）
                sekka_context_process_key_event(ctx, b'j' as u32, 0x4, 0);

                let consumed = sekka_context_process_key_event(ctx, keysym, 0, 0);
                assert_eq!(consumed, 1);

                let output = sekka_context_poll_output(ctx);
                assert!(!output.is_null());
                assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "カ");
                sekka_free_string(output);

                assert_eq!(sekka_context_take_forward_key(ctx), 1);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 選択モードのalt付きキーはその他のキー() {
        unsafe {
            let ctx = sekka_context_new();
            辞書なしのkaで選び直しに入る(ctx);

            let consumed = sekka_context_process_key_event(ctx, b'n' as u32, 0x8, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_free(ctx);
        }
    }

    // === 確定表示状態のキー種別ごとの網羅テスト（VALIDATION.md Wave 0 Gap 3・Pitfall 1） ===

    /// "K","a" を送りCtrl-Jを1回送って確定表示状態を作る（辞書なしなので"か"）。
    /// poll_outputがまだNULLであることを確認してからコンテキストを返す（D-08改）。
    unsafe fn 確定表示状態を作る() -> *mut SekkaContextFfi {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(
                output.is_null(),
                "Ctrl-J直後はまだコミットされないはず（D-08改）"
            );
            ctx
        }
    }

    #[test]
    fn 確定表示状態の非文字キーは語をコミットして転送する() {
        unsafe {
            // Enter / Space / Escape / Tab / 右矢印 / Ctrl付きの'a'（D-12の唯一の例外
            // であるCtrl-Jを除く、確定表示状態で押しうる非文字キー一式）
            for (keysym, modifiers) in [
                (0xFF0Du32, 0u32),
                (0x20u32, 0u32),
                (0xFF1Bu32, 0u32),
                (0xFF09u32, 0u32),
                (0xFF53u32, 0u32),
                (b'a' as u32, 0x4u32),
            ] {
                let ctx = 確定表示状態を作る();

                let consumed = sekka_context_process_key_event(ctx, keysym, modifiers, 0);
                assert_eq!(
                    consumed, 1,
                    "keysym={:#x} modifiers={:#x}",
                    keysym, modifiers
                );

                let output = sekka_context_poll_output(ctx);
                assert!(!output.is_null(), "keysym={:#x}", keysym);
                assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
                sekka_free_string(output);

                assert_eq!(
                    sekka_context_take_forward_key(ctx),
                    1,
                    "keysym={:#x}はアプリへ転送されるはず",
                    keysym
                );
                // 2回目のtake_forward_keyは0（取り出すと内部値が戻る）
                assert_eq!(sekka_context_take_forward_key(ctx), 0);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 確定表示状態のバックスペースは語をコミットして転送する() {
        unsafe {
            // D-13: ローマ字バッファに文字があるときのBackSpaceとは結果が異なるため
            // 別テストにする（バッファがあるときはpreedit編集のみでtake_forward_keyは0）
            let ctx = 確定表示状態を作る();

            let consumed = sekka_context_process_key_event(ctx, 0xFF08, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            assert_eq!(sekka_context_take_forward_key(ctx), 1);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の文字キーは語をコミットして新しい入力を始める() {
        unsafe {
            let ctx = 確定表示状態を作る();

            let consumed = sekka_context_process_key_event(ctx, b'd' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            // 文字キーは転送しない（新しいローマ字入力になる）
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "d");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 記号キーのみのバッファはspaceでraw確定される() {
        // D-27: 素の記号を打ちたいときは、非文字キー（Space）が来たら
        // ローマ字バッファをそのまま確定する既存規則（D-03）をそのまま使う。
        // 記号専用の逃げ道は作らない。
        unsafe {
            let ctx = sekka_context_new();

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), ".");
            sekka_free_string(preedit);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            let consumed = sekka_context_process_key_event(ctx, 0x20, 0, 0);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), ".");
            sekka_free_string(output);
            assert_eq!(sekka_context_take_forward_key(ctx), 1);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の記号キーは語を1回だけコミットして転送しない() {
        // D-28: 確定表示状態で記号キーを押すと、D-12どおり表示中の語を
        // 1回だけコミットし、キー自身はアプリへ転送せず新しいローマ字入力の
        // 1文字目になる。
        unsafe {
            let ctx = 確定表示状態を作る();

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            // 二重コミットしないことを確認（2回目はnull）
            let output2 = sekka_context_poll_output(ctx);
            assert!(output2.is_null(), "同じ語を二重にコミットしてはならない");

            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), ".");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の数字キーは語を1回だけコミットして転送しない() {
        // D-20/D-28: 確定表示状態で数字キーを押しても記号キーと同じく、
        // D-12どおり表示中の語を1回だけコミットし、キー自身はアプリへ転送せず
        // 新しいローマ字入力の1文字目になる。
        unsafe {
            let ctx = 確定表示状態を作る();

            let consumed = sekka_context_process_key_event(ctx, b'1' as u32, 0, 0);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "1");
            sekka_free_string(preedit);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態のctrl_jだけはコミットしない() {
        unsafe {
            let ctx = 確定表示状態を作る();

            // D-12の唯一の例外: Ctrl-Jはコミットせず選び直しに入る
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            assert!(sekka_context_get_candidate_count(ctx) > 0);
            assert_eq!(sekka_context_take_forward_key(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態の修飾キー単独はコミットしない() {
        unsafe {
            for keysym in [0xFFE1u32, 0xFFE3u32] {
                let ctx = 確定表示状態を作る();

                let consumed = sekka_context_process_key_event(ctx, keysym, 0, 0);
                assert_eq!(consumed, 0, "keysym={:#x}", keysym);

                let output = sekka_context_poll_output(ctx);
                assert!(output.is_null());

                let preedit = sekka_context_get_preedit(ctx);
                assert!(!preedit.is_null());
                assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "か");
                sekka_free_string(preedit);

                assert_eq!(sekka_context_take_forward_key(ctx), 0);

                sekka_context_free(ctx);
            }
        }
    }

    #[test]
    fn 確定表示状態の語は二度コミットされない() {
        unsafe {
            let ctx = 確定表示状態を作る();

            sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
            let output1 = sekka_context_poll_output(ctx);
            assert!(!output1.is_null());
            assert_eq!(CStr::from_ptr(output1).to_str().unwrap(), "か");
            sekka_free_string(output1);

            // 2回目のpoll_outputはNULL（同じ語を二重にコミットしない）
            let output2 = sekka_context_poll_output(ctx);
            assert!(output2.is_null());

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 確定表示状態のconfirm_candidateで語がコミットされる() {
        unsafe {
            let ctx = 確定表示状態を作る();

            // D-15のC ABIレベルの固定: confirm_candidateは確定表示状態でも動く
            sekka_context_confirm_candidate(ctx);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "か");
            sekka_free_string(output);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn 選び直し中のconfirm_candidateで選択中の候補がコミットされる() {
        unsafe {
            let ctx = 確定表示状態を作る();

            // 選び直しに入って次候補へ移る（辞書なしのKaはか(0)・カ(1)・Ｋａ(2)・Ka(3)）
            let entered = sekka_context_trigger(ctx);
            assert_eq!(entered, 1);
            let next = sekka_context_process_key_event(ctx, b'j' as u32, 0x4, 0);
            assert_eq!(next, 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 1);

            sekka_context_confirm_candidate(ctx);

            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "カ");
            sekka_free_string(output);

            sekka_context_free(ctx);
        }
    }

    // === 学習の配線（D-41層2、実UserDict経由のC ABI一巡テスト） ===

    /// `実辞書経由で確定すると次回変換で先頭に来る`用の辞書ハンドル一式。
    /// tempdirはテスト終了まで生存させる必要がある（先にdropするとディレクトリが
    /// 消えてsledが失敗する）ので、構造体に保持したまま返す。
    struct 実辞書ハンドル一式 {
        ctx: *mut SekkaContextFfi,
        master_dict: *mut SekkaDictionaryFfi,
        user_dict: *mut SekkaDictionaryFfi,
        _master_tmp: tempfile::TempDir,
        _user_tmp: tempfile::TempDir,
    }

    /// 合成マスタ辞書（`dict_format::write_dict`で不変フォーマットを直接構築、
    /// `immutable_dict.rs`の`create_test_dict`と同じ作法だが`mod tests`に
    /// 閉じているためここに書き写す）＋tempdir上の実`UserDict`を組み合わせ、
    /// `sekka_context_set_dictionaries`にマスタを先・ユーザー辞書を後の順で
    /// 渡す（D-39の並び替えが効いていないと落ちる並び）。
    unsafe fn 実辞書つきコンテキストを作る(
        entries: &[(&str, Vec<DictEntry>)],
    ) -> 実辞書ハンドル一式 {
        unsafe {
            let master_tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let master_path = master_tmp.path().join("master_dict");
            {
                let mut map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
                for (reading, dict_entries) in entries {
                    map.insert(reading.to_string(), dict_entries.clone());
                }
                dict_format::write_dict(&master_path, &map)
                    .expect("テスト用マスタ辞書の作成に失敗");
            }

            let user_tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let user_path = user_tmp.path().join("user_dict");

            let master_path_cstr =
                CString::new(master_path.to_str().unwrap()).expect("CString生成に失敗");
            let user_path_cstr =
                CString::new(user_path.to_str().unwrap()).expect("CString生成に失敗");

            let master_dict = sekka_file_dict_new(master_path_cstr.as_ptr(), ptr::null());
            assert!(!master_dict.is_null());
            let user_dict = sekka_user_dict_new(user_path_cstr.as_ptr(), ptr::null());
            assert!(!user_dict.is_null());

            let ctx = sekka_context_new();
            assert!(!ctx.is_null());

            // マスタを先、ユーザー辞書を後の順で渡す（D-39の並び替えが効いていないと
            // 落ちる並びにする）
            let mut dicts = [master_dict, user_dict];
            sekka_context_set_dictionaries(ctx, dicts.as_mut_ptr(), 2);

            実辞書ハンドル一式 {
                ctx,
                master_dict,
                user_dict,
                _master_tmp: master_tmp,
                _user_tmp: user_tmp,
            }
        }
    }

    #[test]
    fn 実辞書経由で確定すると次回変換で先頭に来る() {
        unsafe {
            let entries = vec![
                DictEntry::new("．"),
                DictEntry::new("・"),
                DictEntry::new("。"),
                DictEntry::new("…"),
            ];
            let handles = 実辞書つきコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            // "." → Ctrl-J で確定表示状態に入る。まだコミットされない（D-08改）
            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let output = sekka_context_poll_output(ctx);
            assert!(
                output.is_null(),
                "Ctrl-J直後はまだコミットされないはず（D-08改）"
            );

            // 再度Ctrl-Jで選び直しに入り、候補列2番目（「。」）へ移る
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            sekka_context_select_candidate(ctx, 2);

            let mut buf: [*mut c_char; 8] = [ptr::null_mut(); 8];
            let count = sekka_context_get_candidates(ctx, buf.as_mut_ptr(), 8, 0);
            assert!(count > 2, "count={}", count);
            assert_eq!(CStr::from_ptr(buf[2]).to_str().unwrap(), "。");
            sekka_free_candidate_list(buf.as_mut_ptr(), count);

            // confirm_candidateで確定・コミットされる（finalize_stagedへ委譲。
            // ここで記録も走る、D-34/D-15）
            sekka_context_confirm_candidate(ctx);
            let output = sekka_context_poll_output(ctx);
            assert!(!output.is_null());
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "。");
            sekka_free_string(output);

            // 続けて再び "." → Ctrl-J → 選び直しに入り、候補列の先頭が「。」になる
            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            let count2 = sekka_context_get_candidate_count(ctx);
            assert!(count2 > 0);
            let mut buf2: [*mut c_char; 8] = [ptr::null_mut(); 8];
            let got2 = sekka_context_get_candidates(ctx, buf2.as_mut_ptr(), 8, 0);
            assert!(got2 > 0);
            assert_eq!(
                CStr::from_ptr(buf2[0]).to_str().unwrap(),
                "。",
                "学習した語が先頭に来るはず"
            );
            sekka_free_candidate_list(buf2.as_mut_ptr(), got2);

            sekka_free_dictionary(handles.master_dict);
            sekka_free_dictionary(handles.user_dict);
            sekka_context_free(ctx);
        }
    }

    /// `書き込み可能辞書がなくても一巡は成功する`用の辞書ハンドル一式（マスタのみ）。
    struct マスタのみハンドル一式 {
        ctx: *mut SekkaContextFfi,
        master_dict: *mut SekkaDictionaryFfi,
        _tmp: tempfile::TempDir,
    }

    unsafe fn マスタのみのコンテキストを作る(
        entries: &[(&str, Vec<DictEntry>)],
    ) -> マスタのみハンドル一式 {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let master_path = tmp.path().join("master_dict");
            {
                let mut map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
                for (reading, dict_entries) in entries {
                    map.insert(reading.to_string(), dict_entries.clone());
                }
                dict_format::write_dict(&master_path, &map)
                    .expect("テスト用マスタ辞書の作成に失敗");
            }

            let master_path_cstr =
                CString::new(master_path.to_str().unwrap()).expect("CString生成に失敗");
            let master_dict = sekka_file_dict_new(master_path_cstr.as_ptr(), ptr::null());
            assert!(!master_dict.is_null());

            let ctx = sekka_context_new();
            assert!(!ctx.is_null());

            let mut dicts = [master_dict];
            sekka_context_set_dictionaries(ctx, dicts.as_mut_ptr(), 1);

            マスタのみハンドル一式 {
                ctx,
                master_dict,
                _tmp: tmp,
            }
        }
    }

    /// `sekka_context_select_candidate` の状態ガード（01.2-REVIEW WR-02）
    ///
    /// `next_candidate` / `prev_candidate` は `state != Selecting` なら何もせず
    /// return するため、ガードが無いと「候補が非空 かつ state != Selecting」で
    /// 無限ループになる。その組み合わせは現状 FFI 境界をまたがない（`convert_and_stage`
    /// が関数を抜ける前に必ず候補を空にする）ので、このテストは公開 API から
    /// 到達できる全状態でこの関数が**必ず戻り、選択を変えない**ことを固定する。
    /// ガード自体の赤先行テストは、不変条件が公開 API から破れない以上書けない。
    #[test]
    fn 選び直し中以外のselect_candidateは戻り選択も変えない() {
        unsafe {
            let entries = vec![
                DictEntry::new("．"),
                DictEntry::new("・"),
                DictEntry::new("。"),
            ];
            let handles = 実辞書つきコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            // 入力中（Input）: 候補は無い
            assert_eq!(sekka_context_get_candidate_index(ctx), -1);
            sekka_context_select_candidate(ctx, 0);
            sekka_context_select_candidate(ctx, 2);
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                -1,
                "入力中のselect_candidateは選択を作らない"
            );

            // 確定表示状態（"." → Ctrl-J。候補は last_commit へ移り candidates は空）
            assert_eq!(sekka_context_process_key_event(ctx, b'.' as u32, 0, 0), 1);
            assert_eq!(sekka_context_trigger(ctx), 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), -1);
            sekka_context_select_candidate(ctx, 0);
            sekka_context_select_candidate(ctx, 2);
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                -1,
                "確定表示状態のselect_candidateは選択を作らない"
            );

            // 選び直し中（Selecting）: ここでだけ動く
            assert_eq!(sekka_context_trigger(ctx), 1);
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);
            sekka_context_select_candidate(ctx, 2);
            assert_eq!(sekka_context_get_candidate_index(ctx), 2);

            // 範囲外indexは選択を変えない（ループにも入らない）
            let count = sekka_context_get_candidate_count(ctx);
            sekka_context_select_candidate(ctx, count);
            sekka_context_select_candidate(ctx, count + 1000);
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                2,
                "範囲外indexは選択を変えない"
            );

            // 先頭へ戻る方向（prev側）も所定の回数で止まる
            sekka_context_select_candidate(ctx, 0);
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);
        }
    }

    #[test]
    fn 書き込み可能辞書がなくても一巡は成功する() {
        // D-35/D-37のFFI側の確認: 書き込み可能辞書（UserDict）を一切渡さない
        // 構成でも、"." → Ctrl-J → 選び直し → 確定 の一巡はクラッシュせず、
        // 「。」がコミットされる。記録できないことが入力をブロックしない。
        unsafe {
            let entries = vec![
                DictEntry::new("．"),
                DictEntry::new("・"),
                DictEntry::new("。"),
                DictEntry::new("…"),
            ];
            let handles = マスタのみのコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            assert!(
                sekka_context_poll_output(ctx).is_null(),
                "Ctrl-J直後はまだコミットされないはず（D-08改）"
            );

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            sekka_context_select_candidate(ctx, 2);

            sekka_context_confirm_candidate(ctx);
            let output = sekka_context_poll_output(ctx);
            assert!(
                !output.is_null(),
                "書き込み可能辞書が無くてもコミットは成功するはず（D-35/D-37）"
            );
            assert_eq!(CStr::from_ptr(output).to_str().unwrap(), "。");
            sekka_free_string(output);

            sekka_free_dictionary(handles.master_dict);
            sekka_context_free(ctx);
        }
    }

    // === D-64/SC7: sekka_context_get_candidates の count/free 契約（folded todo） ===

    #[test]
    fn nulバイトを含む候補があっても戻り値と解放範囲が一致する() {
        unsafe {
            let entries = vec![
                DictEntry::new("候補1"),
                DictEntry::new("候補2"),
                DictEntry::new("候補3\u{0}"),
                DictEntry::new("候補4"),
            ];
            let handles = マスタのみのコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            // 記号分岐（build_symbol_candidates）は辞書エントリの後ろに全角/半角
            // 英字候補を2件追加する（D-05）ため、総数は辞書エントリ数固定ではない。
            // 実際の総数は`get_candidate_count`から取り、辞書エントリの並び
            // （インデックス2がNULバイト、3が「候補4」）だけを固定して検証する。
            let expected_total = sekka_context_get_candidate_count(ctx);
            assert!(
                expected_total >= 4,
                "辞書エントリ4件は少なくとも候補に含まれるはず: {}",
                expected_total
            );

            let mut buf: [*mut c_char; 16] = [ptr::null_mut(); 16];
            let count = sekka_context_get_candidates(ctx, buf.as_mut_ptr(), 16, 0);

            assert_eq!(
                count, expected_total,
                "書き込んだスロット数（NULLを含む）が返るはず"
            );
            assert!(
                buf[2].is_null(),
                "NULバイトを含む候補のスロットはNULLになるはず"
            );
            assert!(
                !buf[3].is_null(),
                "NULスロットより後ろのスロットは書き込まれているはず"
            );
            assert_eq!(CStr::from_ptr(buf[3]).to_str().unwrap(), "候補4");

            // 戻り値どおりの範囲で解放してもクラッシュしない（NULスロットより
            // 後ろの確保済みポインタが取り残されないことの確認そのもの）
            sekka_free_candidate_list(buf.as_mut_ptr(), count);

            sekka_free_dictionary(handles.master_dict);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn offsetが候補数以上なら戻り値は0になる() {
        unsafe {
            let entries = vec![DictEntry::new("候補1"), DictEntry::new("候補2")];
            let handles = マスタのみのコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            let total = sekka_context_get_candidate_count(ctx);
            let mut buf: [*mut c_char; 8] = [ptr::null_mut(); 8];
            let count = sekka_context_get_candidates(ctx, buf.as_mut_ptr(), 8, total);
            assert_eq!(count, 0);

            sekka_free_dictionary(handles.master_dict);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn max_countが候補数より大きければ書いたスロット数だけを返す() {
        unsafe {
            let entries = vec![DictEntry::new("候補1"), DictEntry::new("候補2")];
            let handles = マスタのみのコンテキストを作る(&[(".", entries)]);
            let ctx = handles.ctx;

            let consumed = sekka_context_process_key_event(ctx, b'.' as u32, 0, 0);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            let total = sekka_context_get_candidate_count(ctx);
            let mut buf: [*mut c_char; 32] = [ptr::null_mut(); 32];
            let count = sekka_context_get_candidates(ctx, buf.as_mut_ptr(), 32, 0);
            assert_eq!(
                count, total,
                "配列の残りには触れず書いたスロット数だけを返す"
            );
            sekka_free_candidate_list(buf.as_mut_ptr(), count);

            sekka_free_dictionary(handles.master_dict);
            sekka_context_free(ctx);
        }
    }

    // === SC5: 現行 / 学習前 / 学習後 の打鍵数を実測する（01.4-03 Task 1） ===

    /// `sekka_context_process_key_event`を呼びながら回数を数える。
    unsafe fn 打鍵して数える(
        ctx: *mut SekkaContextFfi,
        keysym: u32,
        modifiers: u32,
        count: &mut u32,
    ) -> c_int {
        *count += 1;
        unsafe { sekka_context_process_key_event(ctx, keysym, modifiers, 0) }
    }

    /// `sekka_context_trigger`を呼びながら回数を数える（D-110: トリガー押下は
    /// 引数なしAPIに委譲するが、ユーザーから見た打鍵数は変わらないので1回と数える）。
    unsafe fn トリガーを打鍵して数える(
        ctx: *mut SekkaContextFfi,
        count: &mut u32,
    ) -> c_int {
        *count += 1;
        unsafe { sekka_context_trigger(ctx) }
    }

    /// ローマ字の文字キーを1文字ずつ打鍵する（各キーが消費されることをassertする）。
    unsafe fn 語を打鍵する(ctx: *mut SekkaContextFfi, word: &str, count: &mut u32) {
        for ch in word.chars() {
            let consumed = unsafe { 打鍵して数える(ctx, ch as u32, 0, count) };
            assert_eq!(consumed, 1, "文字キー{:?}が消費されるはず", ch);
        }
    }

    /// `sekka_context_poll_output`を1回取り出し、`String`にして返す（NULLなら`None`）。
    unsafe fn 出力を取り出す(ctx: *mut SekkaContextFfi) -> Option<String> {
        unsafe {
            let ptr = sekka_context_poll_output(ctx);
            if ptr.is_null() {
                None
            } else {
                let s = CStr::from_ptr(ptr).to_str().unwrap().to_string();
                sekka_free_string(ptr);
                Some(s)
            }
        }
    }

    /// `学習の有無で打鍵数が変わることを実測する`
    ///
    /// SC5（`01.3-UAT.md`テスト4のDeferred Follow-Ups、`01.4-RESEARCH.md`発見3への対応）:
    /// `01.3-CONTEXT.md` D-25の打鍵列3行（現行/学習前/学習後）に書く数値は、
    /// **この関数**がC ABI（`sekka_context_process_key_event`）越しに実際に
    /// キーイベントを送って数えた値である。数値を疑ったときはこのテストを
    /// 読み直し、再実行して再現すること（旧D-25は机上計算だったための失敗を
    /// 繰り返さないための一次情報）。
    ///
    /// 例示語「漢字」（読み「かんじ」）と記号「.」の候補列は、ビルド成果物の
    /// マスタ辞書（`share/sekka/master-dict.db`、gitignored）を`cargo run
    /// --example inspect-dict -- . かんじ`で検査して得た実データ
    /// （2026-09-22実測）を、そのままシード値としてハードコードしている。
    /// このテスト自体はビルド成果物のパスを一切読まないので、ビルド成果物が
    /// 無い環境でも動く。
    ///
    /// 候補選択中のEnterが確定のみで改行を送らない本家挙動
    /// （`emacs/sekka.el:137`）により、学習前・学習後の系列ではEnterが
    /// 2回（1回目=確定のみ、2回目=フラッシュ＋改行転送）必要になる。現行の
    /// 系列は選び直しに入らないので、Enterは1回で「.」のraw確定と改行転送の
    /// 両方が起きる。
    #[test]
    fn 学習の有無で打鍵数が変わることを実測する() {
        // ビルド成果物のマスタ辞書（share/sekka/master-dict.db）の実測データ
        // （2026-09-22、`cargo run --example inspect-dict -- . かんじ`の
        // 標準出力をそのまま転記。キーの並びも実データの格納順のまま）:
        //   .      -> [{"word":"．"},{"word":"・"},{"word":"。"},{"word":"…","annotation":"..."}]
        //   かんじ  -> [{"word":"漢字"},{"word":"幹事","annotation":"manager"},
        //               {"word":"監事","annotation":"inspector"},{"word":"感じ"},
        //               {"word":"寛治","annotation":"年号(1087-1094)"},
        //               {"word":"莞爾","annotation":"にっこり。「-と笑う」"},
        //               {"word":"完爾","annotation":"人名"},{"word":"完治","annotation":"かんち"},
        //               {"word":"官寺","annotation":"⇔私寺"},{"word":"換字"},
        //               {"word":"冠辞","annotation":"枕言葉"},{"word":"完児","annotation":"人名"}]（12件）
        let dot_entries = || {
            vec![
                DictEntry::new("．"),
                DictEntry::new("・"),
                DictEntry::new("。"),
                DictEntry::new("…").with_annotation("..."),
            ]
        };
        let kanji_entries = || {
            vec![
                DictEntry::new("漢字"),
                DictEntry::new("幹事").with_annotation("manager"),
                DictEntry::new("監事").with_annotation("inspector"),
                DictEntry::new("感じ"),
                DictEntry::new("寛治").with_annotation("年号(1087-1094)"),
                DictEntry::new("莞爾").with_annotation("にっこり。「-と笑う」"),
                DictEntry::new("完爾").with_annotation("人名"),
                DictEntry::new("完治").with_annotation("かんち"),
                DictEntry::new("官寺").with_annotation("⇔私寺"),
                DictEntry::new("換字"),
                DictEntry::new("冠辞").with_annotation("枕言葉"),
                DictEntry::new("完児").with_annotation("人名"),
            ]
        };

        const ENTER: u32 = 0xFF0D;
        const CTRL_J: u32 = b'j' as u32;

        unsafe {
            // === 現行: 句点変換を使わず半角ドットのまま「漢字.」＋改行 ===
            let mut count_gendai: u32 = 0;
            let handles =
                実辞書つきコンテキストを作る(
                    &[(".", dot_entries()), ("かんじ", kanji_entries())],
                );
            let ctx = handles.ctx;

            語を打鍵する(ctx, "Kanji", &mut count_gendai);

            let consumed = トリガーを打鍵して数える(ctx, &mut count_gendai);
            assert_eq!(consumed, 1, "Ctrl-Jで「漢字」がステージされるはず");

            let consumed = 打鍵して数える(ctx, b'.' as u32, 0, &mut count_gendai);
            assert_eq!(
                consumed, 1,
                "「.」でステージ中の「漢字」がフラッシュされ、「.」がバッファへ積まれるはず"
            );
            let word_output = 出力を取り出す(ctx).expect("「漢字」がフラッシュされるはず");
            assert_eq!(word_output, "漢字");

            let consumed = 打鍵して数える(ctx, ENTER, 0, &mut count_gendai);
            assert_eq!(
                consumed, 1,
                "Enterで「.」がrawのまま確定されるはず（D-27/D-28）"
            );
            let dot_output = 出力を取り出す(ctx).expect("「.」がraw確定されるはず");
            assert_eq!(dot_output, ".");
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                1,
                "現行の系列ではこのEnterが改行としてアプリへ転送されるはず"
            );

            assert_eq!(
                count_gendai, 8,
                "現行:「Kanji」(5打鍵) + Ctrl-J(1) + .(1) + Enter(1) = 8打鍵"
            );

            sekka_free_dictionary(handles.master_dict);
            sekka_free_dictionary(handles.user_dict);
            sekka_context_free(ctx);

            // === 学習前 → 学習後: 同じコンテキスト・同じ辞書で2巡する ===
            // （学習後は学習前が実際に学習させた状態に依存するため、独立した
            // コンテキストにはできない。現行はこの2つとは無関係な独立コンテキスト）
            let mut count_mae: u32 = 0;
            let handles =
                実辞書つきコンテキストを作る(
                    &[(".", dot_entries()), ("かんじ", kanji_entries())],
                );
            let ctx = handles.ctx;

            // --- 学習前: ユーザー辞書が空の状態で「漢字。」＋改行 ---
            語を打鍵する(ctx, "Kanji", &mut count_mae);

            let consumed = トリガーを打鍵して数える(ctx, &mut count_mae);
            assert_eq!(consumed, 1, "Ctrl-Jで「漢字」がステージされるはず");

            let consumed = 打鍵して数える(ctx, b'.' as u32, 0, &mut count_mae);
            assert_eq!(
                consumed, 1,
                "「.」でステージ中の「漢字」がフラッシュされ、「.」がバッファへ積まれるはず"
            );
            let word_output = 出力を取り出す(ctx).expect("「漢字」がフラッシュされるはず");
            assert_eq!(word_output, "漢字");

            let consumed = トリガーを打鍵して数える(ctx, &mut count_mae);
            assert_eq!(
                consumed, 1,
                "Ctrl-Jで「.」の候補（学習前は先頭が「．」）がステージされるはず"
            );

            let consumed = トリガーを打鍵して数える(ctx, &mut count_mae);
            assert_eq!(consumed, 1, "Ctrl-Jで選び直しに入るはず（begin_reselect）");
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                0,
                "選び直し開始直後は先頭候補「．」（index=0）が選択されているはず"
            );

            let consumed = 打鍵して数える(ctx, CTRL_J, MOD_CTRL, &mut count_mae);
            assert_eq!(consumed, 1, "1回目のnext_candidateで「・」（index=1）へ");
            let consumed = 打鍵して数える(ctx, CTRL_J, MOD_CTRL, &mut count_mae);
            assert_eq!(consumed, 1, "2回目のnext_candidateで「。」（index=2）へ");
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                2,
                "「。」は実測した候補列の3番目（index=2）のはず"
            );

            let consumed = 打鍵して数える(ctx, ENTER, 0, &mut count_mae);
            assert_eq!(
                consumed, 1,
                "1回目のEnterは確定のみ（emacs/sekka.el:137、改行は送らない）"
            );
            assert!(
                出力を取り出す(ctx).is_none(),
                "1回目のEnter直後はまだフラッシュされないはず（D-08改）"
            );
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                0,
                "1回目のEnterでは改行を転送しないはず"
            );

            let consumed = 打鍵して数える(ctx, ENTER, 0, &mut count_mae);
            assert_eq!(
                consumed, 1,
                "2回目のEnterで「。」がフラッシュされ、改行がアプリへ転送されるはず"
            );
            let dot_output = 出力を取り出す(ctx).expect("「。」がフラッシュされるはず");
            assert_eq!(dot_output, "。");
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                1,
                "2回目のEnterで改行がアプリへ転送されるはず"
            );

            assert_eq!(
                count_mae, 13,
                "学習前:「Kanji」(5) + Ctrl-J(1) + .(1) + Ctrl-J(1) + Ctrl-J(1) \
                 + Ctrl-J×2(2) + Enter×2(2) = 13打鍵"
            );

            // --- 学習後: 同じコンテキストのまま、もう一巡（「。」は学習済み） ---
            let mut count_ato: u32 = 0;

            語を打鍵する(ctx, "Kanji", &mut count_ato);

            let consumed = トリガーを打鍵して数える(ctx, &mut count_ato);
            assert_eq!(consumed, 1, "Ctrl-Jで「漢字」がステージされるはず");

            let consumed = 打鍵して数える(ctx, b'.' as u32, 0, &mut count_ato);
            assert_eq!(
                consumed, 1,
                "「.」でステージ中の「漢字」がフラッシュされ、「.」がバッファへ積まれるはず"
            );
            let word_output = 出力を取り出す(ctx).expect("「漢字」がフラッシュされるはず");
            assert_eq!(word_output, "漢字");

            let consumed = トリガーを打鍵して数える(ctx, &mut count_ato);
            assert_eq!(
                consumed, 1,
                "Ctrl-Jで「.」の候補をステージ（学習により先頭が「。」に変わっているはず）"
            );

            let consumed = トリガーを打鍵して数える(ctx, &mut count_ato);
            assert_eq!(consumed, 1, "Ctrl-Jで選び直しに入るはず（begin_reselect）");
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                0,
                "選び直し開始直後、学習済みの「。」が既に先頭（index=0）で選択されているはず"
            );

            let mut buf: [*mut c_char; 8] = [ptr::null_mut(); 8];
            let got = sekka_context_get_candidates(ctx, buf.as_mut_ptr(), 8, 0);
            assert!(got > 0, "got={}", got);
            assert_eq!(
                CStr::from_ptr(buf[0]).to_str().unwrap(),
                "。",
                "学習した「。」が候補列の先頭に来るはず"
            );
            sekka_free_candidate_list(buf.as_mut_ptr(), got);

            let consumed = 打鍵して数える(ctx, ENTER, 0, &mut count_ato);
            assert_eq!(
                consumed, 1,
                "1回目のEnterは確定のみ（emacs/sekka.el:137、改行は送らない）"
            );
            assert!(
                出力を取り出す(ctx).is_none(),
                "1回目のEnter直後はまだフラッシュされないはず（D-08改）"
            );
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                0,
                "1回目のEnterでは改行を転送しないはず"
            );

            let consumed = 打鍵して数える(ctx, ENTER, 0, &mut count_ato);
            assert_eq!(
                consumed, 1,
                "2回目のEnterで「。」がフラッシュされ、改行がアプリへ転送されるはず"
            );
            let dot_output = 出力を取り出す(ctx).expect("「。」がフラッシュされるはず");
            assert_eq!(dot_output, "。");
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                1,
                "2回目のEnterで改行がアプリへ転送されるはず"
            );

            assert_eq!(
                count_ato, 11,
                "学習後:「Kanji」(5) + Ctrl-J(1) + .(1) + Ctrl-J(1) + Ctrl-J(1) + Enter×2(2) \
                 = 11打鍵（「。」が既に先頭なのでnext_candidate用のCtrl-Jが2回分不要になる）"
            );

            sekka_free_dictionary(handles.master_dict);
            sekka_free_dictionary(handles.user_dict);
            sekka_context_free(ctx);
        }
    }

    // === D-102: sekka_context_save_dictionaries / sekka_dictionary_save ===

    #[test]
    fn sekka_context_save_dictionariesはNULLで非0を返す() {
        unsafe {
            let result = sekka_context_save_dictionaries(ptr::null_mut());
            assert_ne!(result, 0);
        }
    }

    #[test]
    fn sekka_context_save_dictionariesは辞書無しのコンテキストで0を返す() {
        unsafe {
            let ctx = sekka_context_new();
            let result = sekka_context_save_dictionaries(ctx);
            assert_eq!(result, 0);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_context_save_dictionariesはユーザー辞書を載せたコンテキストで0を返す() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let dict_path = tmp.path().join("save_test_user_dict");
            let path_cstr = CString::new(dict_path.to_str().unwrap()).expect("CString生成に失敗");
            let mut dict = sekka_user_dict_new(path_cstr.as_ptr(), ptr::null());
            assert!(!dict.is_null());

            let ctx = sekka_context_new();
            sekka_context_set_dictionaries(ctx, &mut dict, 1);

            let result = sekka_context_save_dictionaries(ctx);
            assert_eq!(result, 0);

            sekka_free_dictionary(dict);
            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_dictionary_saveはNULLで非0を返す() {
        unsafe {
            let result = sekka_dictionary_save(ptr::null_mut());
            assert_ne!(result, 0);
        }
    }

    #[test]
    fn sekka_dictionary_saveはユーザー辞書ハンドルで0を返す() {
        unsafe {
            let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
            let dict_path = tmp.path().join("dict_save_user_dict");
            let path_cstr = CString::new(dict_path.to_str().unwrap()).expect("CString生成に失敗");
            let dict = sekka_user_dict_new(path_cstr.as_ptr(), ptr::null());
            assert!(!dict.is_null());

            let result = sekka_dictionary_save(dict);
            assert_eq!(result, 0);

            sekka_free_dictionary(dict);
        }
    }

    // === D-110: sekka_context_trigger（状態3分岐） ===

    #[test]
    fn sekka_context_triggerはNULLで0を返す() {
        unsafe {
            assert_eq!(sekka_context_trigger(ptr::null_mut()), 0);
        }
    }

    #[test]
    fn sekka_context_triggerは初期状態のローマ字バッファを変換する() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'K' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);

            let preedit = sekka_context_get_preedit(ctx);
            assert!(!preedit.is_null());
            assert_eq!(CStr::from_ptr(preedit).to_str().unwrap(), "か");
            sekka_free_string(preedit);

            // 従来のCtrl-Jと同じくまだコミットされない（D-08改）
            let output = sekka_context_poll_output(ctx);
            assert!(output.is_null());

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_context_triggerは確定表示状態で選び直しに入る() {
        unsafe {
            let ctx = 確定表示状態を作る();

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            assert!(
                sekka_context_get_candidate_count(ctx) >= 2,
                "選び直しの候補は2件以上のはず"
            );
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_context_triggerは選び直し中に次候補へ進む() {
        unsafe {
            let ctx = 確定表示状態を作る();

            assert_eq!(sekka_context_trigger(ctx), 1, "選び直し開始のはず");
            assert_eq!(sekka_context_get_candidate_index(ctx), 0);

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 1);
            assert_eq!(
                sekka_context_get_candidate_index(ctx),
                1,
                "選び直し中の再トリガーは次候補へ進むはず（D-109）"
            );

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_context_triggerはバッファも直前確定も無いとき0を返す() {
        unsafe {
            let ctx = sekka_context_new();

            let consumed = sekka_context_trigger(ctx);
            assert_eq!(consumed, 0);
            assert_eq!(sekka_context_get_candidate_count(ctx), 0);

            sekka_context_free(ctx);
        }
    }

    #[test]
    fn sekka_context_triggerは転送フラグを持ち越さない() {
        unsafe {
            let ctx = sekka_context_new();
            sekka_context_process_key_event(ctx, b'k' as u32, 0, 0);
            sekka_context_process_key_event(ctx, b'a' as u32, 0, 0);
            // Enterはローマ字のまま確定して転送する（D-03）。forward_keyがtrueになる。
            let consumed = sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
            assert_eq!(consumed, 1);

            // take_forward_keyを呼ばないまま trigger を呼ぶ
            let _ = sekka_context_trigger(ctx);
            assert_eq!(
                sekka_context_take_forward_key(ctx),
                0,
                "triggerが前イベントの転送フラグを引き継いでしまっている"
            );

            sekka_context_free(ctx);
        }
    }
}
