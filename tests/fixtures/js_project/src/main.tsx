// import "./ghost"
/* require("./ghost") */
import React from "react";
import type { Shape } from "./types";
import {
  first,
  second as other,
} from './util.js';
import "./style.css";
import logo from "./logo.svg?url";
import "./both";
export * from "./dir";
export { z } from "@app/deep/z";

const text = "import x from './ghost'";
const built = `require("./ghost") ${require("./tpl")} }`;
const quote = /'/g;
const lazy = () => import("./lazy");
const page = (name: string) => import(`./pages/${name}`);
const plugin = (name: string) => require(name);
export default () => <p>don't {text.replace(/"/g, "")}</p>;
