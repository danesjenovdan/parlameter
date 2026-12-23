<template>
  <div class="item">
    <div class="column name-col">
      <div>
        <a :href="getLegislationLink(law)" class="funblue-light-hover">
          {{ law.text }}
        </a>
      </div>
    </div>
    <div v-if="showEpaColumn" class="column epa-col">{{ law.epa }}</div>
    <div :class="['column', 'result-col', { 'trail-col': trailHtml }]">
      <!-- eslint-disable-next-line vue/no-v-html -->
      <div v-if="trailHtml" v-html="trailHtml"></div>
      <div v-else>
        <div class="outcome">
          <i :class="['parlaicon', status.iconClass]" />
          <div class="text">{{ $t(status.translationKey) }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import links from '@/_mixins/links.js';
import dateFormatter from '@/_helpers/dateFormatter.js';
import legislationStatus from '@/_helpers/legislationStatus.js';
import legislationTrailHtml from '@/_helpers/legislationTrail.js';

export default {
  name: 'LegislationListItem',
  mixins: [links],
  props: {
    law: {
      type: Object,
      required: true,
    },
    showEpaColumn: {
      type: Boolean,
      default: false,
    },
  },
  computed: {
    status() {
      return legislationStatus(this.law.status);
    },
    trailHtml() {
      return legislationTrailHtml(this.law, this, dateFormatter);
    },
  },
};
</script>

<style lang="scss" scoped>
@use 'parlassets/scss/breakpoints';

.item {
  @include breakpoints.respond-to(mobile) {
    flex-direction: column;
  }

  .column {
    &.name-col {
      flex: 3;
      font-family: 'Roboto Slab', sans-serif;
      font-size: 14px;

      a {
        margin-left: -0.3em;
        padding: 0.15em 0.3em;
        -webkit-box-decoration-break: clone;
        box-decoration-break: clone;
      }
    }

    &.epa-col {
      flex: 0 0 80px;
      margin-left: 30px;
    }

    &.result-col {
      flex: 0 0 160px;
      margin-left: 30px;

      .outcome .text {
        min-width: 92px;

        @include breakpoints.respond-to(mobile) {
          min-width: 75px;
          font-size: 14px !important;
        }
      }

      @include breakpoints.respond-to(mobile) {
        margin-left: 8px;
        margin-top: 25px;
      }

      &.trail-col {
        flex: 0 0 280px;

        @include breakpoints.respond-to(mobile) {
          flex: 0 0 auto;
          margin: 10px 0 0;
        }
      }
    }
  }
}
</style>

<style lang="scss">
// the trail is rendered with v-html, so its styles are not scoped
@use './legislationTrail';

@include legislationTrail.legislation-trail;
</style>
