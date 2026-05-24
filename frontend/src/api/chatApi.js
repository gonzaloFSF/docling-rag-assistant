/**
 * API service for chat operations
 */

import { API_CONFIG } from "../constants/config";

/**
 * Sends a chat message to the backend API
 *
 * @param {string} question - The user's question
 * @returns {Promise<{template: string, images: Object}>} The assistant's response
 * @throws {Error} If the API request fails
 */
export const sendChatMessage = async (question) => {
  try {
    const response = await fetch(
      `${API_CONFIG.BASE_URL}${API_CONFIG.CHAT_ENDPOINT}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
      }
    );

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error("Error sending chat message:", error);
    throw error;
  }
};
