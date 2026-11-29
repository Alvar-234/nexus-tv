import { createRouter, createWebHashHistory } from 'vue-router'
import Apps from './views/Apps.vue'
import Home from './views/Home.vue'
import Library from './views/Library.vue'
import Settings from './views/Settings.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'home', component: Home },
    { path: '/apps', name: 'apps', component: Apps },
    { path: '/library', name: 'library', component: Library },
    { path: '/settings', name: 'settings', component: Settings },
  ],
})
