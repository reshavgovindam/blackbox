import { readRegistryState } from "./vara-rpc.mjs";
console.log("BLACKBOX_STATE=" + JSON.stringify(await readRegistryState()));
