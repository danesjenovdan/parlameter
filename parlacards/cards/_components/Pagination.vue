<template>
  <nav class="pagination-container" :aria-label="$t('pagination')">
    <ul class="pagination">
      <li v-if="page > 1" class="prev">
        <button
          :aria-label="$t('pagination-previous')"
          @click="pageChange($event, page - 1)"
        >
          <span aria-hidden="true">&laquo;</span>
        </button>
      </li>
      <li
        v-for="pageNum in pagesDisplay"
        :key="pageNum"
        :class="{ active: pageNum === page }"
      >
        <span v-if="pageNum < 0" class="separator">…</span>
        <button
          v-else
          :aria-label="
            pageNum === page
              ? $t('pagination-current-page', { page: pageNum })
              : $t('pagination-page', { page: pageNum })
          "
          :aria-current="pageNum === page ? 'page' : null"
          @click="pageChange($event, pageNum)"
        >
          <span>{{ pageNum }}</span>
        </button>
      </li>
      <li v-if="page < pages" class="next">
        <button
          :aria-label="$t('pagination-next')"
          @click="pageChange($event, page + 1)"
        >
          <span aria-hidden="true">&raquo;</span>
        </button>
      </li>
    </ul>
  </nav>
</template>

<script>
import { range } from 'lodash-es';

export default {
  name: 'Pagination',
  props: {
    page: {
      type: Number,
      required: true,
    },
    count: {
      type: Number,
      required: true,
    },
    perPage: {
      type: Number,
      default: 150,
    },
  },
  emits: ['change'],
  computed: {
    pages() {
      return Math.ceil(this.count / this.perPage);
    },
    pagesRange() {
      return range(1, this.pages + 1);
    },
    pagesDisplay() {
      if (this.pages <= 7) {
        return this.pagesRange;
      }
      if (this.page <= 4) {
        return this.pagesRange
          .slice(0, 5)
          .concat([-1])
          .concat(this.pagesRange.slice(-1));
      }
      if (this.pages - this.page < 4) {
        return this.pagesRange
          .slice(0, 1)
          .concat([-1])
          .concat(this.pagesRange.slice(-5));
      }
      return this.pagesRange
        .slice(0, 1)
        .concat([-1])
        .concat(range(this.page - 1, this.page + 2))
        .concat([-2])
        .concat(this.pagesRange.slice(-1));
    },
  },
  methods: {
    pageChange(event, newPage) {
      event.preventDefault();
      if (newPage < 1 || newPage > this.pages) {
        return;
      }
      this.$emit('change', newPage);
    },
  },
};
</script>

<style lang="scss" scoped>
@use 'parlassets/scss/colors';

.pagination-container {
  text-align: center;

  .pagination {
    display: inline-flex;

    li {
      button,
      .separator {
        border: 1px solid colors.$tab-passive;
        border-radius: 50%;
        padding: 0;
        margin: 0 2px;
        height: 28px;
        width: 28px;
        display: flex;
        justify-content: center;
        align-items: center;
        font-size: 14px;
        background: transparent;
        color: colors.$link;
        line-height: 1;

        &:focus-visible {
          outline: 2px solid colors.$link;
          outline-offset: 2px;
        }

        &:hover {
          background-color: colors.$tab-hover;
          color: colors.$white;
        }

        span {
          margin-bottom: -2px;
        }
      }

      .separator,
      .separator:hover {
        background-color: transparent;
        border-color: transparent;
        color: colors.$font-default;
      }

      &.prev,
      &.next {
        button {
          font-size: 20px;
          font-weight: 400;
          overflow: hidden;

          span {
            margin-bottom: 2px;
          }
        }
      }

      &.active {
        button,
        button:hover {
          background-color: colors.$tab-active;
          color: colors.$white;
          font-weight: 700;
        }
      }
    }
  }
}
</style>
