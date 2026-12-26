// The reviewer is a guest: the page loads it only when the server says it is on.
export async function startGuest(options, failed) {
  if (!options.reviewer) {
    return;
  }

  try {
    const { startReviews } = await import('/reviewer/review.js');
    startReviews();
  } catch (error) {
    failed(`The reviewer did not load: ${error.message}`);
  }
}
