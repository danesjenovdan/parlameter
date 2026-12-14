export default (inputElement) => {
  inputElement.select();
  try {
    const done = document.execCommand('copy');
    inputElement.blur();
    return done;
  } catch (e) {
    // eslint-disable-next-line no-console
    console.log('copy to clipboard failed', e);
    return false;
  }
};
