<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue"
import L from "leaflet"
import "leaflet/dist/leaflet.css"

const props = withDefaults(
  defineProps<{
    geojson: GeoJSON.FeatureCollection | null
    mode: "find_region" | "find_location"
    selectedRegion?: string | null
    correctRegion?: string | null
    incorrectRegion?: string | null
    selectedCoordinate?: { lat: number; lng: number } | null
    targetCoordinate?: { lat: number; lng: number; name?: string } | null
    featureProperty?: string
  }>(),
  {
    selectedRegion: null,
    correctRegion: null,
    incorrectRegion: null,
    selectedCoordinate: null,
    targetCoordinate: null,
    featureProperty: "shapeName",
  },
)

const emit = defineEmits<{
  "select-region": [regionName: string]
  "select-coordinate": [coord: { lat: number; lng: number }]
}>()

const mapContainer = ref<HTMLDivElement | null>(null)
let map: L.Map | null = null
let geoJsonLayer: L.GeoJSON | null = null
let selectedMarker: L.CircleMarker | null = null
let targetMarker: L.CircleMarker | null = null

function getFeatureName(feature: GeoJSON.Feature | undefined): string {
  const properties = feature?.properties as Record<string, unknown> | undefined
  if (!properties) return ""
  const value = properties[props.featureProperty] ?? properties.shapeName ?? properties.name
  return typeof value === "string" ? value : ""
}

function featureStyle(feature: GeoJSON.Feature | undefined): L.PathOptions {
  const name = getFeatureName(feature)
  if (props.correctRegion && name === props.correctRegion) {
    return {
      color: "#2b4d34",
      weight: 2,
      fillColor: "#477252",
      fillOpacity: 0.72,
    }
  }
  if (props.incorrectRegion && name === props.incorrectRegion) {
    return {
      color: "#991b1b",
      weight: 2,
      fillColor: "#f87171",
      fillOpacity: 0.45,
    }
  }
  if (props.selectedRegion && name === props.selectedRegion) {
    return {
      color: "#365a40",
      weight: 2,
      fillColor: "#7aa082",
      fillOpacity: 0.55,
    }
  }
  return {
    color: "#477252",
    weight: 1.2,
    fillColor: "#dbe7d8",
    fillOpacity: 0.65,
  }
}

function renderGeoJson() {
  if (!map) return
  if (geoJsonLayer) {
    geoJsonLayer.remove()
    geoJsonLayer = null
  }
  if (!props.geojson) return

  geoJsonLayer = L.geoJSON(props.geojson, {
    style: (feature) => featureStyle(feature),
    onEachFeature: (feature, layer) => {
      const regionName = getFeatureName(feature)
      if (regionName && props.mode === "find_region") {
        layer.bindTooltip(regionName, { sticky: true, direction: "auto" })
      }
      layer.on({
        mouseover: (event) => {
          const targetLayer = event.target as L.Path
          targetLayer.setStyle({ weight: 2.2, fillOpacity: 0.8 })
        },
        mouseout: (event) => {
          geoJsonLayer?.resetStyle(event.target as L.Path)
        },
        click: (event) => {
          if (props.mode === "find_region") {
            if (regionName) emit("select-region", regionName)
          } else {
            const { lat, lng } = event.latlng
            emit("select-coordinate", {
              lat: Number(lat.toFixed(4)),
              lng: Number(lng.toFixed(4)),
            })
          }
        },
      })
    },
  }).addTo(map)

  const bounds = geoJsonLayer.getBounds()
  if (bounds.isValid()) {
    map.fitBounds(bounds, { padding: [16, 16] })
  }
}

function renderMarkers() {
  if (!map) return
  if (selectedMarker) {
    selectedMarker.remove()
    selectedMarker = null
  }
  if (targetMarker) {
    targetMarker.remove()
    targetMarker = null
  }

  if (props.mode === "find_location" && props.selectedCoordinate) {
    selectedMarker = L.circleMarker(
      [props.selectedCoordinate.lat, props.selectedCoordinate.lng],
      {
        radius: 8,
        color: "#1f2937",
        weight: 2,
        fillColor: "#d97706",
        fillOpacity: 0.9,
      },
    ).addTo(map)
    selectedMarker.bindTooltip("Your marker")
  }

  if (props.mode === "find_location" && props.targetCoordinate) {
    targetMarker = L.circleMarker(
      [props.targetCoordinate.lat, props.targetCoordinate.lng],
      {
        radius: 8,
        color: "#14532d",
        weight: 2,
        fillColor: "#22c55e",
        fillOpacity: 0.95,
      },
    ).addTo(map)
    targetMarker.bindTooltip(props.targetCoordinate.name || "Target location")
  }
}

function restyleLayers() {
  if (!geoJsonLayer) return
  geoJsonLayer.setStyle((feature) => featureStyle(feature))
}

onMounted(() => {
  if (!mapContainer.value) return
  map = L.map(mapContainer.value, {
    center: [22.5, 79.0],
    zoom: 4,
    minZoom: 3,
    maxZoom: 9,
    zoomControl: true,
    attributionControl: false,
  })

  map.on("click", (event: L.LeafletMouseEvent) => {
    if (props.mode === "find_location") {
      emit("select-coordinate", {
        lat: Number(event.latlng.lat.toFixed(4)),
        lng: Number(event.latlng.lng.toFixed(4)),
      })
    }
  })

  renderGeoJson()
  renderMarkers()
})

watch(
  () => [props.geojson, props.mode],
  () => {
    renderGeoJson()
    renderMarkers()
  },
)

watch(
  () => [props.selectedRegion, props.correctRegion, props.incorrectRegion],
  () => {
    restyleLayers()
  },
)

watch(
  () => [props.selectedCoordinate, props.targetCoordinate, props.mode],
  () => {
    renderMarkers()
  },
  { deep: true },
)

onBeforeUnmount(() => {
  if (map) {
    map.remove()
    map = null
  }
})
</script>

<template>
  <div class="relative overflow-hidden rounded-2xl border border-black/10 bg-[#eef3ec]">
    <div
      ref="mapContainer"
      class="h-[440px] w-full sm:h-[520px]"
      role="application"
      aria-label="Interactive geographical map"
    />
    <div
      v-if="selectedRegion || selectedCoordinate"
      class="border-t border-black/5 bg-white/90 px-4 py-2 text-xs text-ink"
    >
      <span v-if="mode === 'find_region' && selectedRegion">
        Selected region: <strong>{{ selectedRegion }}</strong>
      </span>
      <span v-else-if="mode === 'find_location' && selectedCoordinate">
        Placed marker: <strong>{{ selectedCoordinate.lat }}° N, {{ selectedCoordinate.lng }}° E</strong>
      </span>
    </div>
  </div>
</template>
