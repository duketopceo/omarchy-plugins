//! The engine's methods. Each turns named fields into the core's numbers,
//! and checks the numbers that come back before anyone acts on them.

use crate::sandbox::{Core, CoreError};
use serde::Deserialize;
use serde::de::DeserializeOwned;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::ops::RangeInclusive;

/// No length in pixels is ever near this.
const PX: RangeInclusive<f64> = -1e7..=1e7;
const LAST_DAY: f64 = 2_932_896.0;
const TIMER_STATES: [&str; 4] = ["idle", "running", "paused", "done"];

#[derive(Debug)]
pub enum ApiError {
    UnknownMethod,
    BadParams(String),
    Core(CoreError),
}

impl ApiError {
    pub fn code(&self) -> &'static str {
        match self {
            Self::UnknownMethod => "unknown_method",
            Self::BadParams(_) | Self::Core(CoreError::Refused(_)) => "bad_params",
            Self::Core(CoreError::Fault(_)) => "core_fault",
            Self::Core(CoreError::Unusable(_)) => "core_off",
        }
    }

    pub fn message(&self) -> String {
        match self {
            Self::UnknownMethod => "no such method".into(),
            Self::BadParams(why) => why.clone(),
            Self::Core(e) => e.to_string(),
        }
    }
}

type Answer = Result<Value, ApiError>;

fn wrong(why: &str) -> ApiError {
    ApiError::Core(CoreError::Fault(format!("it returned {why}")))
}

fn params<T: DeserializeOwned>(value: Value) -> Result<T, ApiError> {
    serde_json::from_value(value).map_err(|e| ApiError::BadParams(e.to_string()))
}

/// Calls a function that always writes exactly `N` numbers.
fn exact<const N: usize>(core: &mut Core, name: &str, input: &[f64]) -> Result<[f64; N], ApiError> {
    let out = core.call(name, input, N).map_err(ApiError::Core)?;
    out.try_into().map_err(|_| wrong("too few numbers"))
}

fn within(numbers: &[f64], range: RangeInclusive<f64>) -> Result<(), ApiError> {
    if numbers.iter().all(|x| range.contains(x)) {
        Ok(())
    } else {
        Err(wrong("a number out of range"))
    }
}

fn truth(x: f64) -> Result<bool, ApiError> {
    match x {
        0.0 => Ok(false),
        1.0 => Ok(true),
        _ => Err(wrong("neither yes nor no")),
    }
}

/// An index below `n`, or nothing for -1.
fn index(x: f64, n: usize) -> Result<Option<usize>, ApiError> {
    if x == -1.0 {
        return Ok(None);
    }
    if x >= 0.0 && x < n as f64 && x.fract() == 0.0 {
        return Ok(Some(x as usize));
    }
    Err(wrong("an index out of range"))
}

fn bit(b: bool) -> f64 {
    f64::from(u8::from(b))
}

pub fn answer(core: &mut Core, method: &str, value: Value) -> Answer {
    let result = dispatch(core, method, value);
    if matches!(result, Err(ApiError::Core(CoreError::Fault(_)))) {
        core.discard();
    }
    result
}

fn dispatch(core: &mut Core, method: &str, value: Value) -> Answer {
    match method {
        "geom" => geom(core, params(value)?),
        "pill" => pill(core, params(value)?),
        "room" => room(core, params(value)?),
        "fit" => fit(core, params(value)?),
        "cardHeight" => card_height(core, params(value)?),
        "rank" => rank(core, params(value)?),
        "todoOrder" => todo_order(core, params(value)?),
        "timer" => timer(core, params(value)?),
        "timerView" => timer_view(core, params(value)?),
        "spring" => spring(core, params(value)?),
        "curve" => curve(core, params(value)?),
        "repeat" => repeat(core, params(value)?),
        _ => Err(ApiError::UnknownMethod),
    }
}

#[derive(Deserialize)]
struct Cutout {
    connector: String,
    width: f64,
    height: f64,
    #[serde(default)]
    top: f64,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Screen {
    name: String,
    width: f64,
    height: f64,
    physical_width: f64,
    physical_height: f64,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Geom {
    #[serde(default)]
    model: String,
    #[serde(default)]
    cutouts: Vec<Cutout>,
    screen: Screen,
    #[serde(default)]
    camera_width: f64,
}

/// `j316` is 316; anything else is 0, a model the core does not know.
fn model_number(model: &str) -> f64 {
    let digits = model.strip_prefix('j').unwrap_or("");
    let plain = digits.len() == 3 && digits.bytes().all(|b| b.is_ascii_digit());
    if plain {
        digits.parse().unwrap_or(0.0)
    } else {
        0.0
    }
}

fn geom(core: &mut Core, p: Geom) -> Answer {
    let s = &p.screen;
    let mut input = vec![
        s.width,
        s.height,
        s.physical_width,
        s.physical_height,
        model_number(&p.model),
        p.camera_width,
        p.cutouts.len() as f64,
    ];
    for c in &p.cutouts {
        let named = !c.connector.is_empty() && s.name.starts_with(&c.connector);
        input.extend([bit(named), c.width, c.height, c.top]);
    }
    let out: [f64; 8] = exact(core, "island_geom", &input)?;
    within(&out, PX)?;
    let [cutout, top, camera, width, height, ear, card_w, card_h] = out;
    Ok(json!({
        "hasCutout": truth(cutout)?, "cutoutTop": top, "cameraWidth": camera,
        "compactWidth": width, "compactHeight": height, "earWidth": ear,
        "card": { "width": card_w, "height": card_h },
    }))
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Pill {
    camera_width: f64,
    compact_height: f64,
    has_cutout: bool,
    want_ear: f64,
    #[serde(default)]
    dots: u32,
    #[serde(default)]
    media: bool,
    #[serde(default)]
    bubble: bool,
    screen_width: Option<f64>,
}

fn pill(core: &mut Core, p: Pill) -> Answer {
    let input = [
        p.camera_width,
        p.compact_height,
        bit(p.has_cutout),
        p.want_ear,
        f64::from(p.dots),
        bit(p.media),
        bit(p.bubble),
        bit(p.screen_width.is_some()),
        p.screen_width.unwrap_or(0.0),
    ];
    let out: [f64; 8] = exact(core, "island_pill", &input)?;
    within(&out, PX)?;
    let [width, height, ear, text, slot, bubble, offset, size] = out;
    let bubble = truth(bubble)?.then(|| json!({ "offset": offset, "size": size }));
    Ok(json!({
        "width": width, "height": height, "earWidth": ear,
        "textWidth": text, "dotSlot": slot, "bubble": bubble,
    }))
}

#[derive(Deserialize)]
struct Room {
    center: f64,
    left: f64,
    right: f64,
    gap: f64,
}

fn room(core: &mut Core, p: Room) -> Answer {
    let out: [f64; 1] = exact(core, "island_room", &[p.center, p.left, p.right, p.gap])?;
    within(&out, 0.0..=1e7)?;
    Ok(json!({ "room": out[0] }))
}

#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum Form {
    Hidden,
    Icon,
    Short,
    Full,
}

#[derive(Deserialize)]
struct Fit {
    room: f64,
    form: Option<Form>,
    full: f64,
    short: f64,
    icon: f64,
    margin: f64,
}

fn fit(core: &mut Core, p: Fit) -> Answer {
    let now = p.form.map_or(-1.0, |f| f64::from(f as u8));
    let input = [p.room, now, p.full, p.short, p.icon, p.margin];
    let [form, width] = exact(core, "island_fit", &input)?;
    let forms = [
        ("hidden", 0.0),
        ("icon", p.icon),
        ("short", p.short),
        ("full", p.full),
    ];
    let (name, wide) = index(form, forms.len())?
        .map(|i| forms[i])
        .ok_or_else(|| wrong("no form"))?;
    if width != wide || width > p.room.max(0.0) {
        return Err(wrong("a pill wider than its room"));
    }
    Ok(json!({ "form": name, "width": width }))
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct CardHeight {
    band: f64,
    pad: f64,
    content: f64,
    gap: f64,
    page_row_h: f64,
    max: f64,
    min: f64,
}

fn card_height(core: &mut Core, p: CardHeight) -> Answer {
    let input = [p.band, p.pad, p.content, p.gap, p.page_row_h, p.max, p.min];
    let out: [f64; 1] = exact(core, "island_card_height", &input)?;
    within(&out, PX)?;
    Ok(json!({ "height": out[0] }))
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Activity {
    id: String,
    #[serde(default)]
    active: bool,
    #[serde(default)]
    text: String,
    until: Option<f64>,
    priority: f64,
    #[serde(default)]
    card_only: bool,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Rank {
    list: Vec<Activity>,
    #[serde(default)]
    held: Vec<String>,
    card_shown: bool,
    now: f64,
}

/// `top`, `second` and `rows` are places in `list`; `held` is ids, to send back next time.
fn rank(core: &mut Core, p: Rank) -> Answer {
    let mut keys: HashMap<&str, usize> = HashMap::new();
    let mut items = Vec::with_capacity(p.list.len() * 6);
    for (i, a) in p.list.iter().enumerate() {
        let key = *keys.entry(&a.id).or_insert(i);
        items.extend([
            bit(a.active && !a.text.is_empty()),
            bit(a.until.is_some()),
            a.until.unwrap_or(0.0),
            a.priority,
            bit(a.card_only),
            key as f64,
        ]);
    }
    let mut held = [-1.0; 3];
    for (slot, id) in held.iter_mut().zip(&p.held) {
        *slot = keys.get(id.as_str()).map_or(-1.0, |&k| k as f64);
    }
    let mut input = vec![
        bit(p.card_shown),
        p.now,
        p.held.len().min(3) as f64,
        held[0],
        held[1],
        held[2],
        p.list.len() as f64,
    ];
    input.extend(items);

    let out: [f64; 8] = exact(core, "island_rank", &input)?;
    let at = |x: f64| index(x, p.list.len());
    let (top, second) = (at(out[0])?, at(out[1])?);
    let rows: Vec<usize> = [at(out[2])?, at(out[3])?].into_iter().flatten().collect();
    let count = index(out[4], 4)?.ok_or_else(|| wrong("no count"))?;
    let mut ids = Vec::with_capacity(count);
    for &x in &out[5..5 + count] {
        ids.push(at(x)?.map_or("", |i| p.list[i].id.as_str()));
    }
    Ok(json!({ "top": top, "second": second, "rows": rows, "held": ids }))
}

#[derive(Deserialize)]
struct Task {
    #[serde(default)]
    done: bool,
    due: Option<f64>,
    added: f64,
}

#[derive(Deserialize)]
struct TodoOrder {
    tasks: Vec<Task>,
}

fn todo_order(core: &mut Core, p: TodoOrder) -> Answer {
    let n = p.tasks.len();
    let input: Vec<f64> = p
        .tasks
        .iter()
        .flat_map(|t| {
            [
                bit(t.done),
                bit(t.due.is_some()),
                t.due.unwrap_or(0.0),
                t.added,
            ]
        })
        .collect();
    let out = core
        .call("island_todo_order", &input, n)
        .map_err(ApiError::Core)?;
    let mut order = Vec::with_capacity(n);
    let mut seen = vec![false; n];
    for x in out {
        let i = index(x, n)?.ok_or_else(|| wrong("no index"))?;
        if std::mem::replace(&mut seen[i], true) {
            return Err(wrong("a task twice"));
        }
        order.push(i);
    }
    if order.len() != n {
        return Err(wrong("too few tasks"));
    }
    Ok(json!({ "order": order }))
}

#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum TimerState {
    Idle,
    Running,
    Paused,
    Done,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct TimerModel {
    state: TimerState,
    ends_at: f64,
    remaining_ms: f64,
    total_ms: f64,
    done_until: f64,
}

impl TimerModel {
    fn numbers(&self) -> [f64; 5] {
        [
            f64::from(self.state as u8),
            self.ends_at,
            self.remaining_ms,
            self.total_ms,
            self.done_until,
        ]
    }
}

fn timer_state(x: f64) -> Result<&'static str, ApiError> {
    index(x, TIMER_STATES.len())?
        .map(|i| TIMER_STATES[i])
        .ok_or_else(|| wrong("no timer state"))
}

#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum TimerOp {
    Start,
    Pause,
    Resume,
    Add,
    Cancel,
    Tick,
}

#[derive(Deserialize)]
struct TimerCall {
    op: TimerOp,
    #[serde(default)]
    ms: f64,
    now: f64,
    model: TimerModel,
}

fn timer(core: &mut Core, p: TimerCall) -> Answer {
    if p.ms < 0.0 {
        return Err(ApiError::BadParams("ms must not be negative".into()));
    }
    let mut input = vec![f64::from(p.op as u8), p.ms, p.now];
    input.extend(p.model.numbers());
    let [state, ends, left, total, done_until] = exact(core, "island_timer", &input)?;
    within(&[ends, left, total, done_until], 0.0..=f64::MAX)?;
    Ok(json!({
        "state": timer_state(state)?, "endsAt": ends, "remainingMs": left,
        "totalMs": total, "doneUntil": done_until,
    }))
}

#[derive(Deserialize)]
struct TimerView {
    now: f64,
    model: TimerModel,
}

fn timer_view(core: &mut Core, p: TimerView) -> Answer {
    let mut input = vec![p.now];
    input.extend(p.model.numbers());
    let out: [f64; 7] = exact(core, "island_timer_view", &input)?;
    let [active, state, left, hours, minutes, seconds, tick] = out;
    within(&[left, hours, tick], 0.0..=f64::MAX)?;
    within(&[minutes, seconds], 0.0..=59.0)?;
    Ok(json!({
        "active": truth(active)?, "state": timer_state(state)?, "remainingMs": left,
        "hours": hours, "minutes": minutes, "seconds": seconds, "nextTickMs": tick,
    }))
}

#[derive(Deserialize)]
struct Spring {
    x: f64,
    v: f64,
    target: f64,
    dt: f64,
    duration: f64,
    bounce: f64,
}

impl Spring {
    fn numbers(&self) -> [f64; 6] {
        [
            self.x,
            self.v,
            self.target,
            self.dt,
            self.duration,
            self.bounce,
        ]
    }
}

fn spring(core: &mut Core, p: Spring) -> Answer {
    let [x, v, settled, near] = exact(core, "island_spring", &p.numbers())?;
    within(&[x], PX)?;
    Ok(json!({ "x": x, "v": v, "settled": truth(settled)?, "nearSettled": truth(near)? }))
}

/// `dt` is the length of one frame.
fn curve(core: &mut Core, p: Spring) -> Answer {
    let out = core
        .call("island_curve", &p.numbers(), 2400)
        .map_err(ApiError::Core)?;
    within(&out, PX)?;
    if out.last() != Some(&p.target) {
        return Err(wrong("a move that misses its target"));
    }
    Ok(json!({ "positions": out }))
}

#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum Every {
    Day,
    Week,
    Month,
    Year,
}

fn one() -> f64 {
    1.0
}

/// Days are counted from 1 January 1970; weekdays from Monday, 0.
#[derive(Deserialize)]
struct Repeat {
    every: Every,
    #[serde(default = "one")]
    interval: f64,
    count: Option<f64>,
    until: Option<f64>,
    #[serde(default)]
    weekdays: Vec<u8>,
    first: f64,
    from: f64,
    limit: usize,
}

fn repeat(core: &mut Core, p: Repeat) -> Answer {
    if !(1..=400).contains(&p.limit) {
        return Err(ApiError::BadParams("limit must be 1 to 400".into()));
    }
    if p.count.is_some() && p.until.is_some() {
        return Err(ApiError::BadParams("give count or until, not both".into()));
    }
    if p.count.is_some_and(|n| n < 1.0) {
        return Err(ApiError::BadParams("count must be at least 1".into()));
    }
    if !p.weekdays.is_empty() && !matches!(p.every, Every::Week) {
        return Err(ApiError::BadParams("weekdays need a weekly repeat".into()));
    }
    let mut mask = 0u8;
    for &day in &p.weekdays {
        if day > 6 {
            return Err(ApiError::BadParams("a weekday is 0 to 6".into()));
        }
        mask |= 1 << day;
    }
    let input = [
        f64::from(p.every as u8),
        p.interval,
        p.count.unwrap_or(0.0),
        bit(p.until.is_some()),
        p.until.unwrap_or(0.0),
        f64::from(mask),
        p.first,
        p.from,
    ];
    let out = core
        .call("island_repeat", &input, p.limit)
        .map_err(ApiError::Core)?;
    let last = p.until.map_or(LAST_DAY, |day| day.min(LAST_DAY));
    within(&out, p.first.max(p.from)..=last)?;
    if out.iter().any(|day| day.fract() != 0.0) || out.windows(2).any(|w| w[0] >= w[1]) {
        return Err(wrong("days out of order"));
    }
    Ok(json!({ "days": out }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_answer_that_fails_its_check_gets_a_fresh_instance() {
        let text = r#"(module
          (memory (export "memory") 1)
          (global $calls (mut f64) (f64.const 0))
          (func (export "blood_alloc") (param i32 i32) (result i32) (i32.const 1024))
          (func (export "blood_free") (param i32 i32))
          (func (export "island_room") (param i32 i32 i32 i32) (result i32)
            (global.set $calls (f64.sub (global.get $calls) (f64.const 1)))
            (f64.store (local.get 2) (global.get $calls)) (i32.const 1)))"#;
        let mut core = Core::new(&wat::parse_str(text).unwrap()).unwrap();
        let ask = json!({ "center": 1, "left": 0, "right": 2, "gap": 0 });
        assert_eq!(
            answer(&mut core, "room", ask).unwrap_err().code(),
            "core_fault"
        );
        assert_eq!(core.call("island_room", &[], 1), Ok(vec![-1.0]));
    }
}
