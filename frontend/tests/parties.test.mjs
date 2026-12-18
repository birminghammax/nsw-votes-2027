import test from "node:test";
import assert from "node:assert/strict";
import { classification, partyColour } from "../app/electorates/seat.ts";

const labor = "Australian Labor Party (NSW Branch)";
const liberal = "The Liberal Party of Australia, New South Wales Division";
const national = "National Party of Australia - NSW";

test("NSW ballot labels use the winner colours", () => {
  assert.equal(partyColour(labor), "#c5253a");
  assert.equal(partyColour(liberal), "#145bb8");
  assert.equal(partyColour(national), "#125333");
  assert.equal(partyColour("The Greens NSW"), "#59bb37");
  assert.equal(partyColour("Independent"), "#007777");
  assert.equal(partyColour("Liberal Democrats"), "#707880");
});

test("classify both orders of the NSW final pair using whole names", () => {
  for (const pair of [labor + " v " + liberal, national + " v " + labor, " ALP vs LIB "])
    assert.equal(classification(pair), "Labor v Coalition");
  for (const pair of ["Labor v Liberal Democrats", liberal + " v Independent"])
    assert.equal(classification(pair), "Non-classic contests");
  assert.equal(classification(null), "Final pair unavailable");
});
