"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const clock = require("./city-clock.js");
const s = (id, iso) => clock.snapshot(id, new Date(iso));
const near = (actual, expected, tolerance = 8) => {
  const num = str => str.split(":").reduce((h,m) => h*60 + Number(m));
  assert.ok(Math.abs(num(actual) - num(expected)) <= tolerance, actual + " vs " + expected);
};

test("default selection is Berlin, invalid IDs cannot overwrite a choice", () => {
  const data = new Map(), storage = {
    getItem: key => data.get(key), setItem: (key, value) => data.set(key, value)
  };
  assert.equal(clock.readCity(storage), "berlin");
  assert.equal(clock.saveCity("hanoi", storage), true);
  assert.equal(clock.readCity(storage), "hanoi");
  assert.equal(clock.saveCity("__proto__", storage), false);
  assert.equal(clock.readCity(storage), "hanoi");
  assert.equal(clock.getCity("bad").name, "Berlin");
  assert.equal(clock.readCity({getItem() { throw Error("blocked"); }}), "berlin");
  assert.equal(clock.saveCity("berlin", {setItem() { throw Error("blocked"); }}), false);
});

test("Berlin IANA DST spring gap and autumn repeated hour", () => {
  for (const [iso, time, zone, offset] of [
    ["2026-03-29T00:59:59Z", "01:59:59", "CET", 60],
    ["2026-03-29T01:00:00Z", "03:00:00", "CEST", 120],
    ["2026-10-25T00:59:59Z", "02:59:59", "CEST", 120],
    ["2026-10-25T01:00:00Z", "02:00:00", "CET", 60]
  ]) {
    const value = s("berlin", iso);
    assert.deepEqual([value.time, value.timeZoneLabel, value.offsetMinutes], [time, zone, offset]);
    assert.ok(value.sunriseEpochMs < value.sunsetEpochMs);
  }
  assert.equal(s("berlin", "2026-03-29T00:00:00Z").sunriseEpochMs,
    s("berlin", "2026-03-29T19:00:00Z").sunriseEpochMs);
});

test("selected civil date updates at Berlin, Vietnam and Auckland midnight", () => {
  for (const [id, before, after] of [
    ["berlin", "2026-12-16T22:59:59Z", "2026-12-16T23:00:00Z"],
    ["hanoi", "2026-12-16T16:59:59Z", "2026-12-16T17:00:00Z"],
    ["auckland", "2026-12-16T10:59:59Z", "2026-12-16T11:00:00Z"]
  ]) {
    const prior = s(id, before), next = s(id, after);
    assert.equal(prior.dateKey, "20261216");
    assert.equal(next.dateKey, "20261217");
    assert.equal(next.time, "00:00:00");
    assert.notEqual(prior.sunriseEpochMs, next.sunriseEpochMs);
  }
});
  
test("sun times fall on civil day and within rough standard solstice windows", () => {
  for (const [id, iso, rise, set] of [
    ["berlin", "2026-06-21T11:00:00Z", "04:43", "21:33"],
    ["berlin", "2026-12-21T11:00:00Z", "08:15", "15:54"],
    ["hanoi", "2026-06-21T05:00:00Z", "05:15", "18:41"],
    ["auckland", "2026-12-21T05:00:00Z", "05:58", "20:39"],
    ["newyork", "2026-06-21T17:00:00Z", "05:25", "20:31"]
  ]) {
    const snap = s(id, iso);
    near(snap.sunrise, rise);
    near(snap.sunset, set);
    assert.equal(clock.snapshot(id, snap.sunriseEpochMs).dateKey, snap.dateKey);
    assert.equal(clock.snapshot(id, snap.sunsetEpochMs).dateKey, snap.dateKey);
  }
});

test("polar day and polar night report no event rather than invented times", () => {
  for (const [month, state] of [["06", "polar-day"], ["12", "polar-night"]]) {
    const snap = s("tromso", "2026-" + month + "-21T12:00:00Z");
    assert.equal(snap.sunState, state);
    assert.equal(snap.sunrise, null);
    assert.equal(snap.sunset, null);
  }
});

test("Frankfurt is independent from Berlin even though both are in the same IANA zone", () => {
  const iso = "2026-12-21T12:00:00Z";
  const berlin = s("berlin", iso);
  const frankfurt = s("frankfurt", iso);
  assert.equal(berlin.time, frankfurt.time);
  assert.notEqual(berlin.sunrise, frankfurt.sunrise);
  assert.equal(frankfurt.city.name, "Frankfurt");
});

test("non-hour offset and no summer adjustment in Vietnam", () => {
  assert.equal(s("kathmandu", "2026-06-21T00:00:00Z").offsetMinutes, 345);
  assert.equal(s("hanoi", "2026-06-21T00:00:00Z").offsetMinutes, 420);
  assert.equal(s("hanoi", "2026-12-21T00:00:00Z").offsetMinutes, 420);
  assert.throws(() => clock.snapshot("berlin", new Date(NaN)), TypeError);
});

test("browser global export works with storage but no network or location APIs", () => {
  const {runInNewContext} = require("node:vm");
  const {readFileSync} = require("node:fs");
  const data = new Map(), storage = {
    getItem: key => data.get(key), setItem: (key, value) => data.set(key, value)
  };
  const ctx = {localStorage: storage, navigator: {get geolocation() { throw Error("GPS"); }},
    fetch() { throw Error("network"); }};
  runInNewContext(readFileSync(require.resolve("./city-clock.js"), "utf8"), ctx);
  const api = ctx.GoldenCityClock;
  assert.equal(api.readCity(), "berlin");
  assert.equal(api.saveCity("hanoi"), true);
  assert.equal(api.snapshot(api.readCity(), Date.parse("2026-03-29T01:00:00Z")).time, "08:00:00");
});
