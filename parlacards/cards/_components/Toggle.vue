<template>
  <div class="toggle">
    <label
      v-for="(optionLabel, optionValue) in options"
      :key="optionValue"
      :class="[
        'option',
        { 'is-large': large, 'is-selected': optionValue === modelValue },
      ]"
    >
      <input
        type="radio"
        :name="uniqueName"
        :value="optionValue"
        :checked="modelValue === optionValue"
        @change="handleClick(optionValue)"
        class="radio-input sr-only"
      />
      <div class="option-content">
        <i class="glyphicon glyphicon-ok"></i>
        <span>{{ optionLabel }}</span>
      </div>
      <div class="width-spacer" aria-hidden="true">
        <i class="glyphicon glyphicon-ok"></i>
        <span>{{ optionLabel }}</span>
      </div>
    </label>
  </div>
</template>

<script>
export default {
  name: 'Toggle',
  props: {
    name: {
      type: String,
      required: true,
    },
    options: {
      type: Object,
      default: () => ({}),
    },
    modelValue: {
      type: [String, Number, Boolean],
      default: '',
    },
    large: {
      type: Boolean,
      default: false,
    },
  },
  emits: ['update:modelValue'],
  computed: {
    uniqueName() {
      return `${this.name}__${this.$root.$options.contextData.mountId}`;
    },
  },
  methods: {
    handleClick(newValue) {
      this.$emit('update:modelValue', newValue);
    },
  },
};
</script>

<style lang="scss" scoped>
@use 'parlassets/scss/colors';

.toggle {
  $height: 40px;

  position: relative;
  display: flex;

  .option {
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: $height;
    margin-bottom: 0;
    padding-block: 6px;
    padding-inline: 12px;
    background: colors.$white;
    border: 1px solid colors.$font-default;
    font-size: 12px;
    color: colors.$font-default;

    cursor: pointer;
    z-index: 1;

    &:not(:last-child) {
      margin-right: -1px;
    }

    &.is-large {
      align-items: center;
      font-size: 14px;
      text-align: center;
      white-space: nowrap;
    }

    &.is-selected {
      background-color: rgba(colors.$dropdown-arrow, 0.2);
      border-color: colors.$dropdown-arrow;
      z-index: 2;
    }

    &:has(.radio-input:focus-visible) {
      border-radius: 2px;
      outline: 2px solid colors.$link;
      outline-offset: 2px;
    }

    .option-content,
    .width-spacer {
      display: flex;

      .glyphicon {
        flex-shrink: 0;
        align-self: center;
        display: none;
        margin-right: 6px;
        margin-bottom: 2px;
        color: colors.$dropdown-arrow;
      }
    }

    .width-spacer {
      height: 0;
      visibility: hidden;
    }

    &.is-selected .option-content,
    .width-spacer {
      font-weight: 500;

      .glyphicon {
        display: inline;
      }
    }
  }
}
</style>
