<template>
  <scroll-shadow ref="shadow">
    <div class="documents" @scroll="$refs.shadow.check($event.currentTarget)">
      <template v-for="(docs, groupName) in groupedDocuments" :key="groupName">
        <div v-if="hasGroups" class="section-name">{{ groupName }}</div>
        <ul class="links">
          <li v-for="doc in docs" :key="doc.id" class="link">
            <div class="icon">
              <div class="parlaicon parlaicon-documents"></div>
            </div>
            <div class="name">
              <a :href="doc.url" target="_blank" class="funblue-light-hover">
                {{ doc.name }}
              </a>
            </div>
          </li>
        </ul>
      </template>
    </div>
  </scroll-shadow>
</template>

<script>
import { groupBy } from 'lodash-es';
import ScrollShadow from '@/_components/ScrollShadow.vue';
import { capitalizeFirst } from '@/_helpers/stringCasing.js';

export default {
  name: 'Documents',
  components: {
    ScrollShadow,
  },
  props: {
    documents: {
      type: Array,
      required: true,
    },
    groupBy: {
      type: String,
      default: 'tags',
      validate: (value) => ['tags', 'group'].includes(value),
    },
    translateGroupKeys: {
      type: Array,
      required: false,
      default: () => [],
    },
  },
  computed: {
    otherGroupTag() {
      return this.$t('other');
    },
    groupedDocuments() {
      if (this.groupBy === 'tags') {
        return groupBy(
          this.documents,
          (document) => document?.tags?.[0]?.name || this.otherGroupTag,
        );
      }
      if (this.groupBy === 'group') {
        return groupBy(
          this.documents,
          (document) =>
            this.translateGroup(document?.group) || this.otherGroupTag,
        );
      }
      return { [this.otherGroupTag]: this.documents };
    },
    hasGroups() {
      const groupKeys = Object.keys(this.groupedDocuments);
      return groupKeys.length > 1 || groupKeys[0] !== this.otherGroupTag;
    },
  },
  methods: {
    translateGroup(groupName) {
      if (this.translateGroupKeys) {
        for (const key of this.translateGroupKeys) {
          if (this.$te(`${key}.${groupName}`)) {
            return this.$t(`${key}.${groupName}`);
          }
        }
        return capitalizeFirst(groupName);
      }
      return groupName;
    },
  },
};
</script>

<style lang="scss" scoped>
@use 'parlassets/scss/colors';

.documents {
  height: 453px;
  margin-top: 13px;
  overflow-y: auto;

  .section-name {
    background-color: colors.$background;
    font-weight: bold;
    padding: 10px;
  }

  .links {
    margin: 0;
    padding: 0;
    list-style: none;

    .link {
      border-bottom: 1px solid colors.$background;
      padding: 15px 0;
      list-style: none;
      display: flex;
      align-items: center;
      font-size: 16px;

      &:last-child {
        border-bottom: 0;
      }

      .icon {
        display: flex;
        padding: 12px;
      }
    }
  }
}
</style>
