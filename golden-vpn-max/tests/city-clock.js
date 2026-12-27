/* Golden VPN Dashboard: offline local civil time and approximate sun-event times. */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.GoldenCityClock = api;
}(typeof globalThis === "object" ? globalThis : this, function () {
  "use strict";
  const DEFAULT_CITY = "berlin";
  const STORAGE_KEY = "golden-vpn.city-clock";
  const cities = [
    ["berlin", "Berlin", "Đức", "Europe/Berlin", 52.5200, 13.4050],
    ["frankfurt", "Frankfurt", "Đức", "Europe/Berlin", 50.1109, 8.6821],
    ["dresden", "Dresden", "Đức", "Europe/Berlin", 51.0504, 13.7373],
    ["hanoi", "Hà Nội", "Việt Nam", "Asia/Ho_Chi_Minh", 21.0278, 105.8342],
    ["danang", "Đà Nẵng", "Việt Nam", "Asia/Ho_Chi_Minh", 16.0544, 108.2022],
    ["hochiminh", "TP. Hồ Chí Minh", "Việt Nam", "Asia/Ho_Chi_Minh", 10.8231, 106.6297],
    ["paris", "Paris", "Pháp", "Europe/Paris", 48.8566, 2.3522],
    ["london", "London", "Vương quốc Anh", "Europe/London", 51.5072, -0.1276],
    ["newyork", "New York", "Hoa Kỳ", "America/New_York", 40.7128, -74.0060],
    ["losangeles", "Los Angeles", "Hoa Kỳ", "America/Los_Angeles", 34.0522, -118.2437],
    ["tokyo", "Tokyo", "Nhật Bản", "Asia/Tokyo", 35.6762, 139.6503],
    ["sydney", "Sydney", "Úc", "Australia/Sydney", -33.8688, 151.2093],
    ["auckland", "Auckland", "New Zealand", "Pacific/Auckland", -36.8485, 174.7633],
    ["tromso", "Tromsø", "Na Uy", "Europe/Oslo", 69.6492, 18.9553],
    ["kathmandu", "Kathmandu", "Nepal", "Asia/Kathmandu", 27.7172, 85.3240]
  ].map(([id, name, country, timeZone, latitude, longitude]) => Object.freeze({
    id, name, country, timeZone, latitude, longitude
  }));
  const byId = new Map(cities.map(city => [city.id, city]));
  const day = 864e5, hour = 36e5, minute = 6e4, rad = Math.PI / 180;
  const formatters = new Map(), sunCache = new Map();

  function format(locale, timeZone, style) {
    const key = [locale, timeZone, style].join("|");
    if (!formatters.has(key)) {
      const styles = {
        clock: {hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"},
        event: {hour: "2-digit", minute: "2-digit", hourCycle: "h23"},
        date: {weekday: "long", day: "2-digit", month: "2-digit", year: "numeric"},
        civil: {year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit",
          minute: "2-digit", second: "2-digit", hourCycle: "h23"},
        zone: {hour: "numeric", timeZoneName: "short", hourCycle: "h23"}
      };
      formatters.set(key, new Intl.DateTimeFormat(locale, Object.assign({
        timeZone, calendar: "gregory", numberingSystem: "latn"
      }, styles[style])));
    }
    return formatters.get(key);
  }

  function civil(ms, timeZone) {
    const parts = {};
    for (const p of format("en-GB", timeZone, "civil").formatToParts(ms)) {
      if (p.type !== "literal") parts[p.type] = Number(p.value);
    }
    return parts;
  }

  function civicDay(p) { return p.year * 10000 + p.month * 100 + p.day; }

  // Search actual instants, rather than adding 24h to local midnight. DST days
  // can be 23h or 25h; some zones change offset at midnight.
  function startOfDay(year, month, date, timeZone) {
    const nominal = Date.UTC(year, month - 1, date);
    const target = new Date(nominal);
    const key = target.getUTCFullYear() * 10000 + (target.getUTCMonth() + 1) * 100 + target.getUTCDate();
    let lo = nominal - 36 * hour, hi = nominal + 36 * hour;
    while (hi - lo > 1000) {
      const mid = Math.floor((lo + hi) / 2000) * 1000;
      if (civicDay(civil(mid, timeZone)) < key) lo = mid;
      else hi = mid;
    }
    return hi;
  }

  // NOAA General Solar Position Calculations:
  // https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF
  // Standard apparent sunrise/set uses a zenith of 90.833 degrees. Fixed
  // coordinates and standard refraction are estimates, not weather data.
  function aboveHorizon(ms, latitude, longitude) {
    const utc = new Date(ms), yr = utc.getUTCFullYear();
    const y0 = Date.UTC(yr, 0), y1 = Date.UTC(yr + 1, 0);
    const y = 2 * Math.PI * ((ms - y0) / day - 0.5) / ((y1 - y0) / day);
    const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(y) - 0.032077 * Math.sin(y)
      - 0.014615 * Math.cos(2 * y) - 0.040849 * Math.sin(2 * y));
    const decl = 0.006918 - 0.399912 * Math.cos(y) + 0.070257 * Math.sin(y)
      - 0.006758 * Math.cos(2 * y) + 0.000907 * Math.sin(2 * y)
      - 0.002697 * Math.cos(3 * y) + 0.00148 * Math.sin(3 * y);
    const solarMinutes = ((ms % day + day) % day) / minute + eq + longitude * 4;
    const angle = (solarMinutes / 4 - 180) * rad;
    return Math.sin(latitude * rad) * Math.sin(decl)
      + Math.cos(latitude * rad) * Math.cos(decl) * Math.cos(angle) >= Math.cos(90.833 * rad);
  }

  function sunEvents(city, p) {
    const key = city.id + "|" + civicDay(p);
    if (sunCache.has(key)) return sunCache.get(key);
    const start = startOfDay(p.year, p.month, p.day, city.timeZone);
    const end = startOfDay(p.year, p.month, p.day + 1, city.timeZone);
    const light = ms => aboveHorizon(ms, city.latitude, city.longitude);
    let at = start, prev = light(at), rise = null, set = null;
    const step = minute;
    for (let next = start + step; at < end - 1; next += step) {
      next = Math.min(next, end - 1);
      const current = light(next);
      if (current !== prev) {
        let lo = at, hi = next;
        while (hi - lo > 1000) {
          const mid = Math.floor((lo + hi) / 2);
          if (light(mid) === prev) lo = mid;
          else hi = mid;
        }
        if (current && rise === null) rise = hi;
        if (!current && set === null) set = hi;
      }
      at = next;
      prev = current;
      if (rise !== null && set !== null) break;
    }
    const value = Object.freeze({rise, set, state: rise !== null || set !== null ? "events"
      : light(start + (end - start) / 2) ? "polar-day" : "polar-night"});
    if (sunCache.size >= 64) sunCache.delete(sunCache.keys().next().value);
    sunCache.set(key, value);
    return value;
  }

  function getCity(id) { return byId.get(id) || byId.get(DEFAULT_CITY); }

  function readCity(storage) {
    try { return getCity((storage || globalThis.localStorage).getItem(STORAGE_KEY)).id; }
    catch (_) { return DEFAULT_CITY; }
  }

  // Caller should only call this from an explicit user's selection event.
  function saveCity(id, storage) {
    if (!byId.has(id)) return false;
    try { (storage || globalThis.localStorage).setItem(STORAGE_KEY, id); return true; }
    catch (_) { return false; }
  }

  function snapshot(cityId = DEFAULT_CITY, now = Date.now(), locale = "vi-VN") {
    const ms = now instanceof Date ? now.getTime() : now;
    if (!Number.isFinite(ms)) throw new TypeError("Invalid clock instant");
    const city = getCity(cityId);
    const p = civil(ms, city.timeZone);
    const sunriseSet = sunEvents(city, p);
    const show = t => t === null ? null : format(locale, city.timeZone, "event").format(t);
    const zone = format("en-GB", city.timeZone, "zone").formatToParts(ms)
      .find(x => x.type === "timeZoneName");
    const utcOfCivil = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
    const offsetMinutes = (utcOfCivil - Math.floor(ms / 1000) * 1000) / minute;
    const numericZone = "UTC" + (offsetMinutes >= 0 ? "+" : "−") +
      String(Math.floor(Math.abs(offsetMinutes) / 60)).padStart(2, "0") + ":" +
      String(Math.abs(offsetMinutes) % 60).padStart(2, "0");
    // Some ICU/WebKit builds use only a GMT offset for Europe/Berlin. The
    // abbreviation fallback labels the IANA-derived offset; it never drives time.
    const short = zone && zone.value;
    const berlinZone = city.timeZone === "Europe/Berlin" || city.timeZone === "Europe/Paris";
    const timeZoneLabel = berlinZone && (offsetMinutes === 60 || offsetMinutes === 120)
      ? (offsetMinutes === 120 ? "CEST" : "CET")
      : short && !/^GMT[+-]/.test(short) ? short : numericZone;
    return {
      city, time: format(locale, city.timeZone, "clock").format(ms),
      date: format(locale, city.timeZone, "date").format(ms),
      dateKey: String(civicDay(p)), timeZoneLabel, offsetMinutes,
      sunrise: show(sunriseSet.rise), sunset: show(sunriseSet.set),
      sunriseEpochMs: sunriseSet.rise, sunsetEpochMs: sunriseSet.set, sunState: sunriseSet.state
    };
  }

  return Object.freeze({DEFAULT_CITY, cities: Object.freeze(cities), getCity, readCity, saveCity, snapshot});
}));

