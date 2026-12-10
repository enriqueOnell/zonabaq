import { mount } from 'svelte'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource/roboto/400.css'
import '@fontsource/roboto/500.css'
import '@fontsource/roboto/700.css'
import 'leaflet/dist/leaflet.css'
import './app.css'
import App from './App.svelte'

const app = mount(App, {
  target: document.getElementById('app'),
})

export default app
