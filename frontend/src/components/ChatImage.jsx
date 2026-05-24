/**
 * ChatImage component - Displays a base64 encoded image
 */

import React from "react";
import "./ChatImage.css";

const ChatImage = ({ base64, alt = "Image" }) => {
  const imageSrc = `${base64}`;

  return (
    <div className="chat-image">
      <img
        src={imageSrc}
        alt={alt}
        className="chat-image__img"
        loading="lazy"
      />
    </div>
  );
};

export default ChatImage;
